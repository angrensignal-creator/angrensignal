import React from "react";
import ReactDOM from "react-dom/client";

import Announcements from "./Announcements.jsx";
import App from "./App.jsx";
import Dashboard from "./Dashboard.jsx";
import "./index.css";

function Root() {
  const path = window.location.pathname.replace(/\/+$/, "");
  if (path === "/dashboard") return <Dashboard page />;
  if (path === "/announcements") return <Announcements />;
  return <App />;
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <Root />
  </React.StrictMode>
);
