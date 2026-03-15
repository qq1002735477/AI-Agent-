"""
代码解释器实现

提供隔离的 Python 代码执行环境，支持超时控制、资源限制和安全验证。
"""

import time
import base64
import logging
from typing import Optional, List, Any
from pydantic import BaseModel, Field
import docker
from docker.errors import ContainerError, ImageNotFound, APIError


logger = logging.getLogger(__name__)


class CodeExecutionResult(BaseModel):
    """代码执行结果"""
    success: bool = Field(description="执行是否成功")
    stdout: str = Field(default="", description="标准输出")
    stderr: str = Field(default="", description="错误输出")
    return_value: Optional[Any] = Field(default=None, description="返回值")
    execution_time: float = Field(default=0.0, description="执行时间（秒）")
    images: List[str] = Field(default_factory=list, description="生成的图片（Base64编码）")


class CodeInterpreter:
    """
    代码解释器
    
    使用 Docker 容器提供隔离的 Python 执行环境，支持：
    - 代码安全性验证
    - 执行超时控制（30秒）
    - 内存限制（512MB）
    - 网络访问禁用
    - 执行日志记录
    """
    
    def __init__(
        self,
        timeout: int = 30,
        memory_limit: str = "512m",
        image: str = "python:3.10-slim"
    ):
        """
        初始化代码解释器
        
        Args:
            timeout: 代码执行超时时间（秒），默认30秒
            memory_limit: 内存限制，默认512MB
            image: Docker镜像名称，默认python:3.10-slim
        """
        self.timeout = timeout
        self.memory_limit = memory_limit
        self.image = image
        self.allowed_packages = ["numpy", "pandas", "matplotlib", "seaborn"]
        
        try:
            self.docker_client = docker.from_env()
            logger.info("Docker client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Docker client: {e}")
            raise RuntimeError(f"Docker initialization failed: {e}")
    
    def validate_code(self, code: str) -> bool:
        """
        验证代码安全性
        
        检查代码中是否包含危险操作，如文件系统访问、网络访问等。
        
        Args:
            code: 要验证的Python代码
            
        Returns:
            bool: 代码是否安全
        """
        # 危险模式列表
        dangerous_patterns = [
            "import os",
            "import sys",
            "import subprocess",
            "import socket",
            "import requests",
            "import urllib",
            "import http",
            "open(",
            "__import__",
            "eval(",
            "exec(",
            "compile(",
            "globals(",
            "locals(",
        ]
        
        code_lower = code.lower()
        for pattern in dangerous_patterns:
            if pattern.lower() in code_lower:
                logger.warning(f"Dangerous pattern detected: {pattern}")
                return False
        
        return True
    
    async def execute_code(self, code: str) -> CodeExecutionResult:
        """
        执行 Python 代码
        
        在隔离的 Docker 容器中执行代码，带超时和资源限制。
        
        Args:
            code: 要执行的Python代码
            
        Returns:
            CodeExecutionResult: 执行结果
        """
        start_time = time.time()
        
        # 验证代码安全性
        if not self.validate_code(code):
            logger.error("Code validation failed: dangerous patterns detected")
            return CodeExecutionResult(
                success=False,
                stdout="",
                stderr="Code validation failed: dangerous operations detected",
                execution_time=time.time() - start_time
            )
        
        # 记录代码执行
        logger.info(f"Executing code (length: {len(code)} chars)")
        logger.debug(f"Code content:\n{code}")
        
        container = None
        try:
            # 创建并运行 Docker 容器
            container = self.docker_client.containers.run(
                image=self.image,
                command=["python", "-c", code],
                detach=True,
                mem_limit=self.memory_limit,
                network_disabled=True,  # 禁止网络访问
                remove=False,  # 先不自动删除，以便获取日志
                stdout=True,
                stderr=True
            )
            
            # 等待执行完成（带超时）
            result = container.wait(timeout=self.timeout)
            exit_code = result.get('StatusCode', -1)
            
            # 获取输出
            stdout = container.logs(stdout=True, stderr=False).decode('utf-8', errors='replace')
            stderr = container.logs(stdout=False, stderr=True).decode('utf-8', errors='replace')
            
            execution_time = time.time() - start_time
            
            # 记录执行结果
            logger.info(f"Code execution completed in {execution_time:.2f}s, exit_code={exit_code}")
            
            # 清理容器
            container.remove(force=True)
            
            return CodeExecutionResult(
                success=(exit_code == 0),
                stdout=stdout,
                stderr=stderr,
                execution_time=execution_time
            )
            
        except docker.errors.ContainerError as e:
            execution_time = time.time() - start_time
            logger.error(f"Container error: {e}")
            
            if container:
                try:
                    container.remove(force=True)
                except Exception:
                    pass
            
            return CodeExecutionResult(
                success=False,
                stdout="",
                stderr=f"Container execution error: {str(e)}",
                execution_time=execution_time
            )
            
        except docker.errors.ImageNotFound:
            execution_time = time.time() - start_time
            logger.error(f"Docker image not found: {self.image}")
            
            return CodeExecutionResult(
                success=False,
                stdout="",
                stderr=f"Docker image not found: {self.image}. Please pull the image first.",
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Code execution error: {e}")
            
            # 超时或其他错误，尝试停止容器
            if container:
                try:
                    container.stop(timeout=1)
                    container.remove(force=True)
                except Exception as cleanup_error:
                    logger.warning(f"Failed to cleanup container: {cleanup_error}")
            
            # 判断是否为超时错误
            error_msg = str(e)
            if "timeout" in error_msg.lower() or execution_time >= self.timeout:
                error_msg = f"Execution timeout: exceeded {self.timeout} seconds limit"
            
            return CodeExecutionResult(
                success=False,
                stdout="",
                stderr=error_msg,
                execution_time=execution_time
            )
    
    def close(self):
        """关闭 Docker 客户端连接"""
        if hasattr(self, 'docker_client'):
            try:
                self.docker_client.close()
                logger.info("Docker client closed")
            except Exception as e:
                logger.warning(f"Error closing Docker client: {e}")
