import StudentDashboard from "../dashboards/StudentDashboard";
import FacultyDashboard from "../dashboards/FacultyDashboard";
import AdminDashboard from "../dashboards/AdminDashboard";

export default function DashboardPage({
  user,
  departments,
  notices,
  faqs,
  deadlines,
  settings,
  onSettingsUpdated,
  showToast,
  refreshPublic,
  navigateTo,
}) {
  if (user.role === "student") {
    return (
      <section className="section-container wide page-fade">
        <StudentDashboard
          user={user}
          departments={departments}
          deadlines={deadlines}
          showToast={showToast}
          navigateTo={navigateTo}
        />
      </section>
    );
  }

  if (user.role === "faculty") {
    return (
      <section className="section-container wide page-fade">
        <FacultyDashboard
          user={user}
          departments={departments}
          showToast={showToast}
          refreshPublic={refreshPublic}
        />
      </section>
    );
  }

  if (user.role === "admin") {
    return (
      <section className="section-container wide page-fade">
        <AdminDashboard
          user={user}
          departments={departments}
          notices={notices}
          faqs={faqs}
          deadlines={deadlines}
          settings={settings}
          onSettingsUpdated={onSettingsUpdated}
          showToast={showToast}
          refreshPublic={refreshPublic}
        />
      </section>
    );
  }

  return null;
}
