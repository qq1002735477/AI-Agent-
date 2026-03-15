import React, { useState, useEffect } from 'react';
import { pluginAPI, Plugin } from '../api/client';
import './PluginsPage.css';

const PluginsPage: React.FC = () => {
  const [plugins, setPlugins] = useState<Plugin[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadPlugins();
  }, []);

  const loadPlugins = async () => {
    setLoading(true);
    try {
      const response = await pluginAPI.list();
      setPlugins(response.data);
    } catch (err: any) {
      setError('加载插件列表失败: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleToggle = async (name: string, enabled: boolean) => {
    try {
      if (enabled) {
        await pluginAPI.disable(name);
      } else {
        await pluginAPI.enable(name);
      }
      await loadPlugins();
    } catch (err: any) {
      setError(`${enabled ? '禁用' : '启用'}插件失败: ` + err.message);
    }
  };

  const handleReload = async (name: string) => {
    try {
      await pluginAPI.reload(name);
      await loadPlugins();
      alert('插件重载成功');
    } catch (err: any) {
      setError('重载插件失败: ' + err.message);
    }
  };

  return (
    <div className="plugins-page">
      <h2>插件管理</h2>

      {error && <div className="error">{error}</div>}

      {loading ? (
        <div className="loading">加载中...</div>
      ) : (
        <div className="plugins-list">
          {plugins.length === 0 ? (
            <div className="no-data">暂无插件</div>
          ) : (
            plugins.map(plugin => (
              <div key={plugin.name} className="plugin-card">
                <div className="plugin-header">
                  <h3>{plugin.name}</h3>
                  <span className={`plugin-status ${plugin.enabled ? 'enabled' : 'disabled'}`}>
                    {plugin.enabled ? '已启用' : '已禁用'}
                  </span>
                </div>
                <p className="plugin-version">版本: {plugin.version}</p>
                <p className="plugin-description">{plugin.description}</p>
                <div className="plugin-actions">
                  <button onClick={() => handleToggle(plugin.name, plugin.enabled)}>
                    {plugin.enabled ? '禁用' : '启用'}
                  </button>
                  <button onClick={() => handleReload(plugin.name)}>重载</button>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default PluginsPage;
