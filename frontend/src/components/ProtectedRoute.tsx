import { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

interface ProtectedRouteProps {
  children: ReactNode
  requiredPermission?: string
  requiredRole?: string
}

const ProtectedRoute = ({
  children,
  requiredPermission,
  requiredRole,
}: ProtectedRouteProps) => {
  const { user, hasPermission, hasRole, loading } = useAuth()

  if (loading) {
    return <div>加载中...</div>
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  if (requiredPermission && !hasPermission(requiredPermission)) {
    return <div>您没有访问此页面的权限</div>
  }

  if (requiredRole && !hasRole(requiredRole)) {
    return <div>您没有访问此页面的角色</div>
  }

  return <>{children}</>
}

export default ProtectedRoute

