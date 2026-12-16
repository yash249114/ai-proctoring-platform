import { useState } from "react";
import { Building2, FileText, Users, Activity, ShieldCheck, ShieldOff, Target, Inbox, Flag, RefreshCw } from "lucide-react";
import DashboardLayout from "../components/layout/DashboardLayout";
import PageHeader from "../components/ui/PageHeader";
import StatCard from "../components/ui/StatCard";
import Card from "../components/ui/Card";
import Button from "../components/ui/Button";
import DataTable from "../components/ui/DataTable";
import Badge from "../components/ui/Badge";
import { showToast } from "../components/ui/Toast";
import useApi from "../hooks/useApi";
import api from "../api/axios";
import { errMsg, formatDate } from "../lib/cn";

export default function AlbusDashboard() {
  const { data: stats, loading: sl, refetch: rs } = useApi("/albus/stats");
  const { data: companies, loading: cl, setData } = useApi("/albus/companies", { initial: [] });
  const { data: invites, loading: il } = useApi("/albus/invitations", { initial: [] });
  const [busy, setBusy] = useState(null);
  const s = stats || {};

  const toggle = async (c) => {
    setBusy(c.id);
    try {
      const { data } = await api.post(`/albus/companies/${c.id}/verify`);
      setData((list) => list.map((x) => (x.id === c.id ? { ...x, is_verified: data.is_verified } : x)));
      showToast(`${c.company_name} ${data.is_verified ? "verified" : "unverified"}`, "success");
      rs({ silent: true });
    } catch (e) {
      showToast(errMsg(e, "Update failed"), "error");
    } finally {
      setBusy(null);
    }
  };

  const columns = [
    {
      header: "Company", accessor: "company_name",
      render: (c) => (
        <div className="flex items-center gap-3">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-foreground/[0.06] text-xs font-semibold text-foreground-muted">{c.company_name.slice(0, 2).toUpperCase()}</span>
          <div className="min-w-0"><p className="truncate font-medium text-foreground">{c.company_name}</p><p className="truncate text-xs text-foreground-subtle">{c.email}</p></div>
        </div>
      ),
    },
    { header: "Assessments", accessor: "assessment_count", render: (c) => <span className="font-mono text-sm">{c.assessment_count}</span> },
    { header: "Candidates", accessor: "active_students", render: (c) => <span className="font-mono text-sm">{c.active_students}</span> },
    { header: "Joined", accessor: "registered_at", render: (c) => <span className="text-xs text-foreground-subtle">{formatDate(c.registered_at)}</span> },
    { header: "Status", accessor: "is_verified", render: (c) => (c.is_verified ? <Badge variant="passed" dot>Verified</Badge> : <Badge variant="warning" dot>Pending</Badge>) },
    {
      header: "", render: (c) => (
        <Button size="xs" variant={c.is_verified ? "ghost" : "secondary"} icon={c.is_verified ? ShieldOff : ShieldCheck} loading={busy === c.id} onClick={() => toggle(c)}>
          {c.is_verified ? "Revoke" : "Verify"}
        </Button>
      ),
    },
  ];

  const inviteColumns = [
    { header: "Company", accessor: "company_name", render: (r) => <span className="font-medium text-foreground">{r.company_name}</span> },
    { header: "Sent to", accessor: "albus_id", render: (r) => <div><p className="text-sm text-foreground">{r.student_name || "Student"}</p><p className="font-mono text-xs text-foreground-subtle">{r.albus_id}</p></div> },
    { header: "Assessment", accessor: "assessment_title" },
    { header: "Email", accessor: "email_sent", render: (r) => (r.email_sent ? <Badge variant="passed" dot>Sent</Badge> : <Badge variant="warning" dot>Not sent</Badge>) },
    { header: "Date", accessor: "sent_at", render: (r) => <span className="text-xs text-foreground-subtle">{formatDate(r.sent_at)}</span> },
  ];

  return (
    <DashboardLayout title="Platform">
      <PageHeader scene="knot" eyebrow="Albus admin" title="Platform overview" description="Every tenant, assessment and session across the platform."
        actions={<Button size="sm" variant="ghost" icon={RefreshCw} onClick={() => rs()}>Refresh</Button>} />
      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard loading={sl} label="Companies" value={s.total_companies ?? 0} icon={Building2} color="indigo" hint={`${s.verified_companies ?? 0} verified`} />
        <StatCard loading={sl} label="Assessments" value={s.total_assessments ?? 0} icon={FileText} color="blue" />
        <StatCard loading={sl} label="Candidates" value={s.total_students ?? 0} icon={Users} color="emerald" hint={`${s.total_submissions ?? 0} submissions`} />
        <StatCard loading={sl} label="Live sessions" value={s.active_sessions ?? 0} icon={Activity} color="amber" />
      </div>
      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard loading={sl} label="Average score" value={s.avg_score ?? 0} suffix="%" icon={Target} color="indigo" />
        <StatCard loading={sl} label="Issue reports" value={s.open_reports ?? 0} icon={Flag} color="red" />
        <StatCard loading={sl} label="Contact requests" value={s.contacts ?? 0} icon={Inbox} color="blue" />
      </div>
      <Card className="mt-6 animate-slide-up">
        <DataTable columns={columns} data={companies || []} loading={cl} searchable sortable paginated pageSize={10} searchPlaceholder="Search companies…"
          emptyIcon={Building2} emptyTitle="No companies yet" emptyDescription="Registered organisations will appear here." />
      </Card>
      <h2 className="mb-1 mt-10 text-xl text-foreground">Assessments sent</h2>
      <p className="mb-3 text-sm text-foreground-muted">Which company sent which exam to which student.</p>
      <Card className="animate-slide-up">
        <DataTable columns={inviteColumns} data={invites || []} loading={il} sortable paginated pageSize={10}
          emptyIcon={Inbox} emptyTitle="Nothing sent yet" emptyDescription="Invitations show up here when a company sends an exam from a student's profile." />
      </Card>
    </DashboardLayout>
  );
}
