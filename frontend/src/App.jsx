import { useCallback, useEffect, useState } from "react";
import LandingPage from "./components/LandingPage.jsx";
import { DonorMenuPage, NewDonorPage, CheckDonationPage } from "./components/DonorFlow.jsx";
import { NgoMenuPage, NgoCheckResponsePage, NgoRequestPage } from "./components/NgoFlow.jsx";
import { AdminGatePage, AdminDashboardPage } from "./components/AdminFlow.jsx";

function parseLocation() {
  const path = window.location.pathname.replace(/\/+$/, "") || "/";
  const params = new URLSearchParams(window.location.search);
  return { path, params };
}

export default function App() {
  const [loc, setLoc] = useState(parseLocation);
  const [adminAuthed, setAdminAuthed] = useState(
    () => sessionStorage.getItem("warmshare_admin_auth") === "1"
  );

  const navigate = useCallback((to) => {
    window.history.pushState({}, "", to);
    setLoc(parseLocation());
    window.scrollTo({ top: 0, behavior: "auto" });
  }, []);

  useEffect(() => {
    const onPop = () => setLoc(parseLocation());
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  function handleLogout() {
    sessionStorage.removeItem("warmshare_admin_auth");
    setAdminAuthed(false);
    navigate("/");
  }

  switch (loc.path) {
    case "/donor":
      return <DonorMenuPage onNavigate={navigate} />;
    case "/donor/new":
      return <NewDonorPage onNavigate={navigate} />;
    case "/donor/check":
      return (
        <CheckDonationPage
          onNavigate={navigate}
          initialId={loc.params.get("id") || ""}
        />
      );
    case "/ngo":
      return <NgoMenuPage onNavigate={navigate} />;
    case "/ngo/check":
      return <NgoCheckResponsePage onNavigate={navigate} />;
    case "/ngo/request":
      return <NgoRequestPage onNavigate={navigate} />;
    case "/admin":
      return adminAuthed ? (
        <AdminDashboardPage onNavigate={navigate} onLogout={handleLogout} />
      ) : (
        <AdminGatePage
          onNavigate={navigate}
          onAuthenticated={() => setAdminAuthed(true)}
        />
      );
    default:
      return <LandingPage onNavigate={navigate} />;
  }
}
