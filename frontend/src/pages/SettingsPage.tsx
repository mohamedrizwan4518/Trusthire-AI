import { useEffect, useState } from "react";
import { Settings } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiRequest } from "@/lib/api";
import type { User } from "@/types/api";
import { AlertBanner, Badge, Card } from "@/components/ui/primitives";

export function SettingsPage() {
  const { user } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [adminError, setAdminError] = useState<string | null>(null);

  useEffect(() => {
    if (user?.role === "admin") {
      Promise.all([
        apiRequest<User[]>("/auth/users"),
        apiRequest<any[]>("/auth/audit-logs?limit=25"),
      ])
        .then(([u, logs]) => {
          setUsers(u);
          setAuditLogs(logs);
        })
        .catch((e) => setAdminError(e.message));
    }
  }, [user]);

  const toggleRole = async (target: User) => {
    const newRole = target.role === "admin" ? "recruiter" : "admin";
    try {
      const updated = await apiRequest<User>(`/auth/users/${target.id}`, {
        method: "PATCH",
        body: JSON.stringify({ role: newRole }),
      });
      setUsers((prev) => prev.map((u) => (u.id === target.id ? updated : u)));
    } catch (e: any) {
      setAdminError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight flex items-center gap-2">
          <Settings className="h-5 w-5 text-primary" /> Settings & Governance
        </h1>
        <p className="text-xs text-muted-foreground">
          User profile, role-based access control, and security audit logs.
        </p>
      </div>

      <Card className="p-5 space-y-2 text-xs">
        <div className="text-sm font-semibold">Current Authenticated Profile</div>
        <div><span className="text-muted-foreground">Name:</span> {user?.full_name}</div>
        <div><span className="text-muted-foreground">Email:</span> {user?.email}</div>
        <div className="flex items-center gap-2">
          <span className="text-muted-foreground">Role:</span>
          <Badge tone={user?.role === "admin" ? "violet" : "blue"}>{user?.role}</Badge>
        </div>
      </Card>

      {user?.role !== "admin" ? (
        <AlertBanner
          tone="info"
          title="Recruiter Account"
          description="User role management and system-wide audit logs require an Administrator account."
        />
      ) : (
        <div className="space-y-6">
          {adminError && <AlertBanner tone="error" title="Admin Error" description={adminError} />}
          <Card className="p-5">
            <h2 className="text-sm font-semibold mb-3">Registered Users</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b text-left text-muted-foreground">
                    <th className="py-2 pr-3">Name</th>
                    <th className="py-2 pr-3">Email</th>
                    <th className="py-2 pr-3">Role</th>
                    <th className="py-2">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="py-2 pr-3 font-medium">{u.full_name}</td>
                      <td className="py-2 pr-3 text-muted-foreground">{u.email}</td>
                      <td className="py-2 pr-3">
                        <Badge tone={u.role === "admin" ? "violet" : "blue"}>{u.role}</Badge>
                      </td>
                      <td className="py-2">
                        {u.id !== user.id && (
                          <button
                            onClick={() => toggleRole(u)}
                            className="text-primary hover:underline font-medium"
                          >
                            Switch to {u.role === "admin" ? "Recruiter" : "Admin"}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <Card className="p-5">
            <h2 className="text-sm font-semibold mb-3">Recent Security Audit Logs</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b text-left text-muted-foreground">
                    <th className="py-2 pr-3">Action</th>
                    <th className="py-2 pr-3">Resource</th>
                    <th className="py-2 pr-3">User ID</th>
                    <th className="py-2">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y font-mono">
                  {auditLogs.map((l) => (
                    <tr key={l.id}>
                      <td className="py-2 pr-3">{l.action}</td>
                      <td className="py-2 pr-3">{l.resource_type} {l.resource_id ? `#${l.resource_id}` : ""}</td>
                      <td className="py-2 pr-3">{l.user_id ?? "anon"}</td>
                      <td className="py-2 text-muted-foreground">{l.created_at}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
