import { useQuery } from '@tanstack/react-query'
import api from '../services/api'

const Home = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['health'],
    queryFn: () => api.get('/health'),
  })

  return (
    <div className="space-y-6">
      <div className="text-center">
        <h1 className="text-4xl font-bold text-gray-900 mb-2">
          欢迎使用 FastAPI 高并发项目
        </h1>
        <p className="text-lg text-gray-600">
          多租户、RBAC、微服务架构
        </p>
      </div>

      <div className="card">
        <h2 className="text-2xl font-semibold text-gray-800 mb-4">系统状态</h2>
        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            <span className="ml-3 text-gray-600">加载中...</span>
          </div>
        ) : (
          <div className="space-y-3">
            <div className="flex items-center justify-between py-2 border-b border-gray-200">
              <span className="font-medium text-gray-700">后端状态:</span>
              <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                data?.data?.status === 'healthy'
                  ? 'bg-green-100 text-green-800'
                  : 'bg-red-100 text-red-800'
              }`}>
                {data?.data?.status === 'healthy' ? '✅ 健康' : '❌ 异常'}
              </span>
            </div>
            <div className="flex items-center justify-between py-2">
              <span className="font-medium text-gray-700">版本:</span>
              <span className="text-gray-600">1.0.0</span>
            </div>
          </div>
        )}
      </div>

      <div className="card">
        <h2 className="text-2xl font-semibold text-gray-800 mb-4">功能特性</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[
            'FastAPI 高并发支持',
            'PostgreSQL 持久化存储',
            'Celery 异步任务和定时任务',
            'ClickHouse CDC 数据同步',
            'Redis 任务队列',
            '分布式部署支持',
            '雪花算法唯一ID生成',
            '前后端分离架构',
            '多租户隔离',
            'RBAC 权限控制',
            'OAuth 登录',
            '实时消息推送',
          ].map((feature, index) => (
            <div
              key={index}
              className="flex items-center space-x-2 p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
            >
              <span className="text-green-500">✅</span>
              <span className="text-gray-700">{feature}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

export default Home
