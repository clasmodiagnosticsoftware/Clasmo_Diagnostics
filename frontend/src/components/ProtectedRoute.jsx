import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { userHasPermission } from '../utils/rolePermissions';
import { defaultHomeForRole } from '../utils/roles';

export default function ProtectedRoute({
  children,
  adminOnly = false,
  allowedRoles,
  requirePermission,
}) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading && !user) {
    return <div className="dash-main"><p>Loading...</p></div>;
  }

  if (!user) {
    const next = encodeURIComponent(`${location.pathname}${location.search}${location.hash}`);
    return <Navigate to={`/login?next=${next}`} replace />;
  }
  const isSuperAdmin = user.role === 'super_admin';
  if (adminOnly && user.role !== 'admin' && !isSuperAdmin) {
    return <Navigate to={defaultHomeForRole(user.role)} replace />;
  }
  if (requirePermission && !userHasPermission(user, requirePermission)) {
    return <Navigate to={defaultHomeForRole(user.role)} replace />;
  }
  if (!requirePermission && allowedRoles?.length && !allowedRoles.includes(user.role)) {
    return <Navigate to={defaultHomeForRole(user.role)} replace />;
  }

  return children;
}
