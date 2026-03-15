"""
代码解释器单元测试
"""

import pytest
import time
from unittest.mock import Mock, MagicMock, patch
from src.code_interpreter import CodeInterpreter, CodeExecutionResult


class TestCodeExecutionResult:
    """测试 CodeExecutionResult 数据类"""
    
    def test_create_success_result(self):
        """测试创建成功的执行结果"""
        result = CodeExecutionResult(
            success=True,
            stdout="Hello, World!",
            stderr="",
            execution_time=0.5
        )
        
        assert result.success is True
        assert result.stdout == "Hello, World!"
        assert result.stderr == ""
        assert result.execution_time == 0.5
        assert result.return_value is None
        assert result.images == []
    
    def test_create_failure_result(self):
        """测试创建失败的执行结果"""
        result = CodeExecutionResult(
            success=False,
            stdout="",
            stderr="NameError: name 'x' is not defined",
            execution_time=0.1
        )
        
        assert result.success is False
        assert result.stdout == ""
        assert "NameError" in result.stderr
        assert result.execution_time == 0.1
    
    def test_default_values(self):
        """测试默认值"""
        result = CodeExecutionResult(success=True)
        
        assert result.success is True
        assert result.stdout == ""
        assert result.stderr == ""
        assert result.return_value is None
        assert result.execution_time == 0.0
        assert result.images == []


class TestCodeInterpreter:
    """测试 CodeInterpreter 类"""
    
    @pytest.fixture
    def mock_docker_client(self):
        """模拟 Docker 客户端"""
        with patch('docker.from_env') as mock_from_env:
            mock_client = MagicMock()
            mock_from_env.return_value = mock_client
            yield mock_client
    
    @pytest.fixture
    def interpreter(self, mock_docker_client):
        """创建代码解释器实例"""
        return CodeInterpreter()
    
    def test_init_default_params(self, mock_docker_client):
        """测试默认参数初始化"""
        interpreter = CodeInterpreter()
        
        assert interpreter.timeout == 30
        assert interpreter.memory_limit == "512m"
        assert interpreter.image == "python:3.10-slim"
        assert "numpy" in interpreter.allowed_packages
        assert "pandas" in interpreter.allowed_packages
    
    def test_init_custom_params(self, mock_docker_client):
        """测试自定义参数初始化"""
        interpreter = CodeInterpreter(
            timeout=60,
            memory_limit="1g",
            image="python:3.11"
        )
        
        assert interpreter.timeout == 60
        assert interpreter.memory_limit == "1g"
        assert interpreter.image == "python:3.11"
    
    def test_init_docker_failure(self):
        """测试 Docker 初始化失败"""
        with patch('docker.from_env', side_effect=Exception("Docker not available")):
            with pytest.raises(RuntimeError, match="Docker initialization failed"):
                CodeInterpreter()
    
    def test_validate_code_safe(self, interpreter):
        """测试安全代码验证"""
        safe_code = """
import numpy as np
import pandas as pd
x = 1 + 2
print(x)
"""
        assert interpreter.validate_code(safe_code) is True
    
    def test_validate_code_dangerous_import_os(self, interpreter):
        """测试危险代码：import os"""
        dangerous_code = "import os\nos.system('rm -rf /')"
        assert interpreter.validate_code(dangerous_code) is False
    
    def test_validate_code_dangerous_import_sys(self, interpreter):
        """测试危险代码：import sys"""
        dangerous_code = "import sys\nsys.exit()"
        assert interpreter.validate_code(dangerous_code) is False
    
    def test_validate_code_dangerous_subprocess(self, interpreter):
        """测试危险代码：subprocess"""
        dangerous_code = "import subprocess\nsubprocess.call(['ls'])"
        assert interpreter.validate_code(dangerous_code) is False
    
    def test_validate_code_dangerous_open(self, interpreter):
        """测试危险代码：open()"""
        dangerous_code = "open('/etc/passwd', 'r')"
        assert interpreter.validate_code(dangerous_code) is False
    
    def test_validate_code_dangerous_eval(self, interpreter):
        """测试危险代码：eval()"""
        dangerous_code = "eval('__import__(\"os\").system(\"ls\")')"
        assert interpreter.validate_code(dangerous_code) is False
    
    def test_validate_code_dangerous_exec(self, interpreter):
        """测试危险代码：exec()"""
        dangerous_code = "exec('import os')"
        assert interpreter.validate_code(dangerous_code) is False
    
    def test_validate_code_dangerous_socket(self, interpreter):
        """测试危险代码：socket"""
        dangerous_code = "import socket\ns = socket.socket()"
        assert interpreter.validate_code(dangerous_code) is False
    
    def test_validate_code_dangerous_requests(self, interpreter):
        """测试危险代码：requests"""
        dangerous_code = "import requests\nrequests.get('http://example.com')"
        assert interpreter.validate_code(dangerous_code) is False
    
    @pytest.mark.asyncio
    async def test_execute_code_validation_failure(self, interpreter):
        """测试代码验证失败"""
        dangerous_code = "import os\nos.system('ls')"
        
        result = await interpreter.execute_code(dangerous_code)
        
        assert result.success is False
        assert "dangerous operations detected" in result.stderr
        assert result.stdout == ""
    
    @pytest.mark.asyncio
    async def test_execute_code_success(self, interpreter, mock_docker_client):
        """测试成功执行代码"""
        code = "print('Hello, World!')"
        
        # 模拟容器
        mock_container = MagicMock()
        mock_container.wait.return_value = {'StatusCode': 0}
        mock_container.logs.side_effect = [
            b"Hello, World!\n",  # stdout
            b""  # stderr
        ]
        mock_docker_client.containers.run.return_value = mock_container
        
        result = await interpreter.execute_code(code)
        
        assert result.success is True
        assert "Hello, World!" in result.stdout
        assert result.stderr == ""
        assert result.execution_time >= 0  # 执行时间应该被记录
        
        # 验证 Docker 调用参数
        mock_docker_client.containers.run.assert_called_once()
        call_kwargs = mock_docker_client.containers.run.call_args[1]
        assert call_kwargs['image'] == "python:3.10-slim"
        assert call_kwargs['mem_limit'] == "512m"
        assert call_kwargs['network_disabled'] is True
        assert call_kwargs['detach'] is True
    
    @pytest.mark.asyncio
    async def test_execute_code_with_error(self, interpreter, mock_docker_client):
        """测试执行代码出错"""
        code = "print(undefined_variable)"
        
        # 模拟容器返回错误
        mock_container = MagicMock()
        mock_container.wait.return_value = {'StatusCode': 1}
        mock_container.logs.side_effect = [
            b"",  # stdout
            b"NameError: name 'undefined_variable' is not defined"  # stderr
        ]
        mock_docker_client.containers.run.return_value = mock_container
        
        result = await interpreter.execute_code(code)
        
        assert result.success is False
        assert result.stdout == ""
        assert "NameError" in result.stderr
        assert result.execution_time >= 0  # 执行时间应该被记录
    
    @pytest.mark.asyncio
    async def test_execute_code_timeout(self, interpreter, mock_docker_client):
        """测试代码执行超时"""
        code = "import time\ntime.sleep(100)"
        
        # 模拟容器超时
        mock_container = MagicMock()
        mock_container.wait.side_effect = Exception("timeout")
        mock_docker_client.containers.run.return_value = mock_container
        
        result = await interpreter.execute_code(code)
        
        assert result.success is False
        assert "timeout" in result.stderr.lower()
        
        # 验证容器被停止和删除
        mock_container.stop.assert_called_once()
        mock_container.remove.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_code_container_error(self, interpreter, mock_docker_client):
        """测试容器执行错误"""
        code = "print('test')"
        
        # 模拟容器错误
        from docker.errors import ContainerError
        mock_docker_client.containers.run.side_effect = ContainerError(
            container="test",
            exit_status=1,
            command="python",
            image="python:3.10-slim",
            stderr=b"Container error"
        )
        
        result = await interpreter.execute_code(code)
        
        assert result.success is False
        assert "Container execution error" in result.stderr
    
    @pytest.mark.asyncio
    async def test_execute_code_image_not_found(self, interpreter, mock_docker_client):
        """测试 Docker 镜像不存在"""
        code = "print('test')"
        
        # 模拟镜像不存在
        from docker.errors import ImageNotFound
        mock_docker_client.containers.run.side_effect = ImageNotFound("Image not found")
        
        result = await interpreter.execute_code(code)
        
        assert result.success is False
        assert "Docker image not found" in result.stderr
        assert "python:3.10-slim" in result.stderr
    
    @pytest.mark.asyncio
    async def test_execute_code_memory_limit(self, interpreter, mock_docker_client):
        """测试内存限制配置"""
        code = "x = [1] * 1000"
        
        mock_container = MagicMock()
        mock_container.wait.return_value = {'StatusCode': 0}
        mock_container.logs.side_effect = [b"", b""]
        mock_docker_client.containers.run.return_value = mock_container
        
        await interpreter.execute_code(code)
        
        # 验证内存限制参数
        call_kwargs = mock_docker_client.containers.run.call_args[1]
        assert call_kwargs['mem_limit'] == "512m"
    
    @pytest.mark.asyncio
    async def test_execute_code_network_disabled(self, interpreter, mock_docker_client):
        """测试网络访问被禁用"""
        code = "print('test')"
        
        mock_container = MagicMock()
        mock_container.wait.return_value = {'StatusCode': 0}
        mock_container.logs.side_effect = [b"test\n", b""]
        mock_docker_client.containers.run.return_value = mock_container
        
        await interpreter.execute_code(code)
        
        # 验证网络被禁用
        call_kwargs = mock_docker_client.containers.run.call_args[1]
        assert call_kwargs['network_disabled'] is True
    
    @pytest.mark.asyncio
    async def test_execute_code_cleanup_on_success(self, interpreter, mock_docker_client):
        """测试成功执行后清理容器"""
        code = "print('test')"
        
        mock_container = MagicMock()
        mock_container.wait.return_value = {'StatusCode': 0}
        mock_container.logs.side_effect = [b"test\n", b""]
        mock_docker_client.containers.run.return_value = mock_container
        
        await interpreter.execute_code(code)
        
        # 验证容器被删除
        mock_container.remove.assert_called_once_with(force=True)
    
    @pytest.mark.asyncio
    async def test_execute_code_cleanup_on_error(self, interpreter, mock_docker_client):
        """测试执行出错后清理容器"""
        code = "print('test')"
        
        mock_container = MagicMock()
        mock_container.wait.side_effect = Exception("Some error")
        mock_docker_client.containers.run.return_value = mock_container
        
        await interpreter.execute_code(code)
        
        # 验证容器被停止和删除
        mock_container.stop.assert_called_once()
        mock_container.remove.assert_called_once()
    
    def test_close(self, interpreter, mock_docker_client):
        """测试关闭 Docker 客户端"""
        interpreter.close()
        
        mock_docker_client.close.assert_called_once()
    
    def test_close_with_error(self, interpreter, mock_docker_client):
        """测试关闭时出错不会抛出异常"""
        mock_docker_client.close.side_effect = Exception("Close error")
        
        # 不应该抛出异常
        interpreter.close()


class TestCodeInterpreterEdgeCases:
    """测试边界情况"""
    
    @pytest.fixture
    def mock_docker_client(self):
        """模拟 Docker 客户端"""
        with patch('docker.from_env') as mock_from_env:
            mock_client = MagicMock()
            mock_from_env.return_value = mock_client
            yield mock_client
    
    @pytest.fixture
    def interpreter(self, mock_docker_client):
        """创建代码解释器实例"""
        return CodeInterpreter()
    
    @pytest.mark.asyncio
    async def test_execute_empty_code(self, interpreter, mock_docker_client):
        """测试执行空代码"""
        code = ""
        
        mock_container = MagicMock()
        mock_container.wait.return_value = {'StatusCode': 0}
        mock_container.logs.side_effect = [b"", b""]
        mock_docker_client.containers.run.return_value = mock_container
        
        result = await interpreter.execute_code(code)
        
        assert result.success is True
        assert result.stdout == ""
        assert result.stderr == ""
    
    @pytest.mark.asyncio
    async def test_execute_code_with_unicode(self, interpreter, mock_docker_client):
        """测试执行包含 Unicode 字符的代码"""
        code = "print('你好，世界！')"
        
        mock_container = MagicMock()
        mock_container.wait.return_value = {'StatusCode': 0}
        mock_container.logs.side_effect = [
            "你好，世界！\n".encode('utf-8'),
            b""
        ]
        mock_docker_client.containers.run.return_value = mock_container
        
        result = await interpreter.execute_code(code)
        
        assert result.success is True
        assert "你好，世界！" in result.stdout
    
    @pytest.mark.asyncio
    async def test_execute_code_with_multiline_output(self, interpreter, mock_docker_client):
        """测试多行输出"""
        code = "for i in range(3):\n    print(i)"
        
        mock_container = MagicMock()
        mock_container.wait.return_value = {'StatusCode': 0}
        mock_container.logs.side_effect = [
            b"0\n1\n2\n",
            b""
        ]
        mock_docker_client.containers.run.return_value = mock_container
        
        result = await interpreter.execute_code(code)
        
        assert result.success is True
        assert "0" in result.stdout
        assert "1" in result.stdout
        assert "2" in result.stdout
    
    def test_validate_code_case_insensitive(self, interpreter):
        """测试代码验证大小写不敏感"""
        dangerous_code = "IMPORT OS"
        assert interpreter.validate_code(dangerous_code) is False
        
        dangerous_code = "Import Os"
        assert interpreter.validate_code(dangerous_code) is False
    
    @pytest.mark.asyncio
    async def test_execution_time_recorded(self, interpreter, mock_docker_client):
        """测试执行时间被正确记录"""
        code = "print('test')"
        
        mock_container = MagicMock()
        mock_container.wait.return_value = {'StatusCode': 0}
        mock_container.logs.side_effect = [b"test\n", b""]
        mock_docker_client.containers.run.return_value = mock_container
        
        result = await interpreter.execute_code(code)
        
        assert result.execution_time >= 0  # 执行时间应该被记录
        assert result.execution_time < 10  # 应该很快完成
