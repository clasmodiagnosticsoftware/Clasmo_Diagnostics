import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import Footer from '../../components/Footer';
import Layout from '../../components/Layout';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import { ROLE_LABELS, ROLE_OPTIONS, ROLES, getSignupRoleOptionsForUser } from '../../utils/roles';
import { FEATURE_GROUPS, PRICE_ALWAYS_VISIBLE_ROLES } from '../../utils/rolePermissions';

const HIDDEN_LOGIN_FEATURES = new Set(['manage_roles', 'my_business']);

function roleBadgeClass(role) {
  switch (role) {
    case ROLES.ADMIN: return 'role-badge role-badge-admin';
    case ROLES.TECHNICIAN: return 'role-badge role-badge-tech';
    case ROLES.PATHOLOGIST: return 'role-badge role-badge-patho';
    case ROLES.SUPER_FRANCHISEE:
    case ROLES.FRANCHISEE:
    case ROLES.SUB_FRANCHISE:
      return 'role-badge role-badge-franchise';
    default: return 'role-badge role-badge-user';
  }
}

function emptyPermissions() {
  return Object.fromEntries(
    FEATURE_GROUPS.flatMap((group) => group.features.map((feature) => [feature.key, false])),
  );
}

export default function RoleManagement() {
  const { user, refreshUser } = useAuth();
  const [zones, setZones] = useState([]);
  const [users, setUsers] = useState([]);
  const [selectedZoneId, setSelectedZoneId] = useState('');
  const [selectedRole, setSelectedRole] = useState('');
  const [selectedUserId, setSelectedUserId] = useState(null);
  const [loginSearch, setLoginSearch] = useState('');
  const [permissionDraft, setPermissionDraft] = useState(emptyPermissions);
  const [passwordDraft, setPasswordDraft] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [assignRole, setAssignRole] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadingUsers, setLoadingUsers] = useState(false);
  const [savingPermissions, setSavingPermissions] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const [savingRole, setSavingRole] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const assignableRoles = useMemo(
    () => getSignupRoleOptionsForUser(user).filter((option) => option.value !== ROLES.SUPER_ADMIN),
    [user],
  );

  const roleChoices = useMemo(
    () => ROLE_OPTIONS.filter((option) => option.value !== ROLES.SUPER_ADMIN),
    [],
  );

  const visibleUsers = useMemo(() => {
    const q = loginSearch.trim().toLowerCase();
    const list = users.filter((row) => row.role !== ROLES.SUPER_ADMIN);
    if (!q) return list;
    return list.filter((row) => {
      const hay = [row.username, row.display_name, row.mobile, row.email].join(' ').toLowerCase();
      return hay.includes(q);
    });
  }, [users, loginSearch]);

  const selectedUser = useMemo(
    () => users.find((row) => row.id === selectedUserId) || null,
    [users, selectedUserId],
  );

  const permissionHasChanges = selectedUser && FEATURE_GROUPS.some((group) => (
    group.features.some((feature) => (
      !HIDDEN_LOGIN_FEATURES.has(feature.key)
      && Boolean(permissionDraft[feature.key]) !== Boolean(selectedUser.permissions?.[feature.key])
    ))
  ));

  const loadZones = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const zoneData = await api.getZones();
      setZones(Array.isArray(zoneData) ? zoneData : []);
    } catch (err) {
      setError(err.message || 'Unable to load zones.');
    } finally {
      setLoading(false);
    }
  }, []);

  const loadUsers = useCallback(async (zoneId, role) => {
    if (!zoneId || !role) {
      setUsers([]);
      setSelectedUserId(null);
      return;
    }
    setLoadingUsers(true);
    setError('');
    try {
      const userData = await api.getUsers({
        zone_id: zoneId,
        role,
        is_active: true,
      });
      const list = (Array.isArray(userData) ? userData : []).filter((row) => row.role !== ROLES.SUPER_ADMIN);
      setUsers(list);
      setSelectedUserId((current) => (list.some((row) => row.id === current) ? current : null));
    } catch (err) {
      setError(err.message || 'Unable to load logins.');
      setUsers([]);
      setSelectedUserId(null);
    } finally {
      setLoadingUsers(false);
    }
  }, []);

  useEffect(() => {
    loadZones();
  }, [loadZones]);

  useEffect(() => {
    loadUsers(selectedZoneId, selectedRole);
  }, [loadUsers, selectedZoneId, selectedRole]);

  useEffect(() => {
    if (!selectedUser) {
      setPermissionDraft(emptyPermissions());
      setPasswordDraft('');
      setAssignRole('');
      setShowPassword(false);
      return;
    }
    setPermissionDraft({ ...emptyPermissions(), ...(selectedUser.permissions || {}) });
    setPasswordDraft(selectedUser.login_password || '');
    setAssignRole(selectedUser.role);
    setShowPassword(false);
  }, [selectedUser]);

  const selectLogin = (row) => {
    setSelectedUserId(row.id);
    setSuccess('');
    setError('');
  };

  const togglePermission = (key) => {
    if (HIDDEN_LOGIN_FEATURES.has(key)) return;
    if (
      selectedUser
      && PRICE_ALWAYS_VISIBLE_ROLES.includes(selectedUser.role)
      && (key === 'show_price' || key === 'show_mrp')
    ) {
      return;
    }
    setPermissionDraft((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const setGroupPermissions = (group, enabled) => {
    setPermissionDraft((prev) => {
      const next = { ...prev };
      group.features.forEach((feature) => {
        if (HIDDEN_LOGIN_FEATURES.has(feature.key)) return;
        if (
          selectedUser
          && PRICE_ALWAYS_VISIBLE_ROLES.includes(selectedUser.role)
          && (feature.key === 'show_price' || feature.key === 'show_mrp')
        ) {
          next[feature.key] = true;
          return;
        }
        next[feature.key] = enabled;
      });
      return next;
    });
  };

  const handleSavePermissions = async () => {
    if (!selectedUser) return;
    setSavingPermissions(true);
    setError('');
    setSuccess('');
    try {
      const updated = await api.updateUserPermissions(selectedUser.id, {
        permissions: permissionDraft,
      });
      setUsers((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      setSuccess(`Features saved for ${updated.display_name || updated.username}. This login must sign in again to refresh the menu.`);
      if (updated.id === user?.id) await refreshUser({ silent: true });
    } catch (err) {
      setError(err.message || 'Unable to save login features.');
    } finally {
      setSavingPermissions(false);
    }
  };

  const handleResetPermissions = async () => {
    if (!selectedUser) return;
    setSavingPermissions(true);
    setError('');
    setSuccess('');
    try {
      const updated = await api.updateUserPermissions(selectedUser.id, { reset: true });
      setUsers((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      setSuccess(`Features for ${updated.display_name || updated.username} reset to the ${ROLE_LABELS[updated.role] || updated.role} defaults.`);
      if (updated.id === user?.id) await refreshUser({ silent: true });
    } catch (err) {
      setError(err.message || 'Unable to reset login features.');
    } finally {
      setSavingPermissions(false);
    }
  };

  const handleSavePassword = async () => {
    if (!selectedUser) return;
    const nextPassword = passwordDraft.trim();
    if (nextPassword.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }
    setSavingPassword(true);
    setError('');
    setSuccess('');
    try {
      const updated = await api.updateUserPassword(selectedUser.id, nextPassword);
      setUsers((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      setPasswordDraft(updated.login_password || nextPassword);
      setSuccess(`Password updated for ${updated.display_name || updated.username}.`);
    } catch (err) {
      setError(err.message || 'Unable to update password.');
    } finally {
      setSavingPassword(false);
    }
  };

  const handleSaveRole = async () => {
    if (!selectedUser || !assignRole || assignRole === selectedUser.role) return;
    setSavingRole(true);
    setError('');
    setSuccess('');
    try {
      const updated = await api.updateUserRole(selectedUser.id, assignRole);
      setSuccess(`User ${updated.display_name || updated.username} assigned to ${ROLE_LABELS[updated.role]}.`);
      if (updated.role !== selectedRole) {
        setUsers((prev) => prev.filter((item) => item.id !== updated.id));
        setSelectedUserId(null);
      } else {
        setUsers((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      }
    } catch (err) {
      setError(err.message || 'Unable to update user role.');
    } finally {
      setSavingRole(false);
    }
  };

  return (
    <Layout activePage="administration">
      <main className="dash-main admin-content-main">
        <nav className="breadcrumb" aria-label="Breadcrumb">
          <ul>
            <li><Link to="/search">Home</Link></li>
            <li><Link to="/administration">Administration</Link></li>
            <li>User Management</li>
            <li>Role Management</li>
          </ul>
        </nav>

        <section className="role-management-panel">
          <div className="role-management-header">
            <div>
              <h2 className="change-password-title">Role Management</h2>
              <p className="role-management-subtitle">
                Select a zone, then a role, then a login. Tick the software features that login may use.
              </p>
            </div>
            <button
              type="button"
              className="btn-outline"
              onClick={() => {
                loadZones();
                loadUsers(selectedZoneId, selectedRole);
              }}
              disabled={loading || loadingUsers}
            >
              Refresh
            </button>
          </div>

          {error && <p className="change-password-message error" role="alert">{error}</p>}
          {success && <p className="change-password-message success" role="status">{success}</p>}

          <form className="role-user-filter-bar" onSubmit={(event) => event.preventDefault()}>
            <label className="role-user-filter-field">
              <span>1. Zone</span>
              <select
                value={selectedZoneId}
                onChange={(event) => {
                  setSelectedZoneId(event.target.value);
                  setSelectedRole('');
                  setSelectedUserId(null);
                  setUsers([]);
                  setLoginSearch('');
                  setSuccess('');
                }}
                disabled={loading}
              >
                <option value="">Select zone…</option>
                {zones.map((zone) => (
                  <option key={zone.id} value={zone.id}>
                    {zone.name} ({zone.code})
                  </option>
                ))}
              </select>
            </label>
            <label className="role-user-filter-field">
              <span>2. Role</span>
              <select
                value={selectedRole}
                onChange={(event) => {
                  setSelectedRole(event.target.value);
                  setSelectedUserId(null);
                  setLoginSearch('');
                  setSuccess('');
                }}
                disabled={!selectedZoneId}
              >
                <option value="">Select role…</option>
                {roleChoices.map((option) => (
                  <option key={option.value} value={option.value}>{option.label}</option>
                ))}
              </select>
            </label>
            <label className="role-user-filter-field role-user-filter-search">
              <span>Search login</span>
              <input
                type="search"
                value={loginSearch}
                onChange={(event) => setLoginSearch(event.target.value)}
                placeholder="Name, username, mobile"
                disabled={!selectedRole}
              />
            </label>
          </form>

          <div className="role-login-layout">
            <aside className="role-list-panel">
              <h3 className="role-section-title">3. Logins</h3>
              {!selectedZoneId && <p className="role-panel-empty">Select a zone first.</p>}
              {selectedZoneId && !selectedRole && <p className="role-panel-empty">Select a role to list logins.</p>}
              {selectedRole && loadingUsers && <p className="role-panel-empty">Loading logins...</p>}
              {selectedRole && !loadingUsers && visibleUsers.length === 0 && (
                <p className="role-panel-empty">No logins in this zone and role.</p>
              )}
              {selectedRole && !loadingUsers && visibleUsers.map((row) => (
                <button
                  key={row.id}
                  type="button"
                  className={`role-list-item${selectedUserId === row.id ? ' is-active' : ''}`}
                  onClick={() => selectLogin(row)}
                >
                  <span className="role-login-name">{row.display_name || row.username}</span>
                  <span className="role-list-meta">{row.username}</span>
                  <span className={roleBadgeClass(row.role)}>{ROLE_LABELS[row.role] || row.role}</span>
                  {row.permissions_customized && (
                    <span className="role-custom-badge">Custom features</span>
                  )}
                </button>
              ))}
            </aside>

            <div className="role-detail-panel">
              {!selectedUser && (
                <p className="role-panel-empty">Select a login to choose which features it may use.</p>
              )}
              {selectedUser && (
                <>
                  <div className="role-detail-header">
                    <div>
                      <h3 className="role-section-title">
                        4. Features for {selectedUser.display_name || selectedUser.username}
                      </h3>
                      <p className="role-management-subtitle" style={{ marginTop: 0 }}>
                        {selectedUser.permissions_customized
                          ? 'This login uses custom feature ticks.'
                          : `This login currently follows the ${ROLE_LABELS[selectedUser.role] || selectedUser.role} defaults.`}
                      </p>
                    </div>
                    <div className="role-feature-actions">
                      <button
                        type="button"
                        className="btn-outline btn-sm"
                        onClick={handleResetPermissions}
                        disabled={savingPermissions || !selectedUser.permissions_customized}
                      >
                        Reset to role defaults
                      </button>
                      <button
                        type="button"
                        className="btn-blue btn-sm"
                        onClick={handleSavePermissions}
                        disabled={savingPermissions || !permissionHasChanges}
                      >
                        {savingPermissions ? 'Saving...' : 'Save features'}
                      </button>
                    </div>
                  </div>

                  {FEATURE_GROUPS.map((group) => {
                    const features = group.features.filter((feature) => !HIDDEN_LOGIN_FEATURES.has(feature.key));
                    if (!features.length) return null;
                    return (
                      <section key={group.id} className="role-feature-group">
                        <div className="role-feature-group-header">
                          <h4 className="role-permissions-title">{group.label}</h4>
                          <div className="role-feature-group-actions">
                            <button type="button" className="btn-outline btn-sm" onClick={() => setGroupPermissions(group, true)}>
                              Allow all
                            </button>
                            <button type="button" className="btn-outline btn-sm" onClick={() => setGroupPermissions(group, false)}>
                              Deny all
                            </button>
                          </div>
                        </div>
                        <div className="role-permissions-grid">
                          {features.map((feature) => {
                            const lockedAmount = PRICE_ALWAYS_VISIBLE_ROLES.includes(selectedUser.role)
                              && (feature.key === 'show_price' || feature.key === 'show_mrp');
                            return (
                              <label key={feature.key} className={`role-permission-item${feature.key === 'entry_section' ? ' role-permission-item--accent' : ''}`}>
                                <input
                                  type="checkbox"
                                  checked={Boolean(permissionDraft[feature.key])}
                                  onChange={() => togglePermission(feature.key)}
                                  disabled={lockedAmount}
                                />
                                <span>{feature.label}</span>
                              </label>
                            );
                          })}
                        </div>
                      </section>
                    );
                  })}
                  {PRICE_ALWAYS_VISIBLE_ROLES.includes(selectedUser.role) && (
                    <p className="role-readonly-note">Admin logins always see Price and MRP.</p>
                  )}

                  <div className="role-login-account">
                    <h4 className="role-permissions-title">Login account</h4>
                    <div className="role-form-grid">
                      <div className="change-password-field">
                        <label htmlFor="login-password">Password</label>
                        <div className="role-password-cell">
                          <input
                            id="login-password"
                            type={showPassword ? 'text' : 'password'}
                            value={passwordDraft}
                            onChange={(event) => setPasswordDraft(event.target.value)}
                            autoComplete="new-password"
                          />
                          <label className="role-password-show">
                            <input
                              type="checkbox"
                              checked={showPassword}
                              onChange={() => setShowPassword((prev) => !prev)}
                            />
                            Show
                          </label>
                          <button
                            type="button"
                            className="btn-outline btn-sm"
                            onClick={handleSavePassword}
                            disabled={savingPassword || passwordDraft.trim().length < 8 || passwordDraft === (selectedUser.login_password || '')}
                          >
                            {savingPassword ? 'Saving...' : 'Set'}
                          </button>
                        </div>
                      </div>
                      <div className="change-password-field">
                        <label htmlFor="login-role">Assign role</label>
                        <div className="role-password-cell">
                          <select
                            id="login-role"
                            value={assignRole}
                            onChange={(event) => setAssignRole(event.target.value)}
                            disabled={selectedUser.id === user?.id}
                          >
                            {assignableRoles.map((option) => (
                              <option key={option.value} value={option.value}>{option.label}</option>
                            ))}
                          </select>
                          <button
                            type="button"
                            className="btn-blue btn-sm"
                            onClick={handleSaveRole}
                            disabled={savingRole || selectedUser.id === user?.id || assignRole === selectedUser.role}
                          >
                            {savingRole ? 'Saving...' : 'Update'}
                          </button>
                        </div>
                        {selectedUser.id === user?.id && (
                          <span className="role-self-note">Your account</span>
                        )}
                      </div>
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </Layout>
  );
}
