import React from "react";
import ReactDOM from "react-dom/client";

import App from "./App.jsx";
import Dashboard from "./Dashboard.jsx";
import "./index.css";

function Root() {
  const isDashboard = window.location.pathname.replace(/\/+$/, "") === "/dashboard";
  return isDashboard ? <Dashboard page /> : <App />;
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <Root />
  </React.StrictMode>
);
