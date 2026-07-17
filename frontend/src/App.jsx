import React, { useEffect, useState } from "react";
import Landing from "./components/Landing.jsx";
import Analyzer from "./components/Analyzer.jsx";
import { fetchHealth } from "./api.js";

export default function App() {
  const [view, setView] = useState("home");
  const [health, setHealth] = useState(null);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => setHealth(null));
  }, []);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 16);
    window.addEventListener("scroll", onScroll);
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  function go(target) {
    setView(target);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <>
      <nav className={`nav ${scrolled ? "nav--solid" : ""} ${view === "home" ? "nav--home" : ""}`}>
        <button className="nav__brand" onClick={() => go("home")}>
          <span className="nav__logo">◈</span> Eco-Integrity
        </button>

        {view === "home" ? (
          <div className="nav__links">
            <a href="#how">How it works</a>
            <a href="#metrics">Metrics</a>
            <a href="#examples">Examples</a>
            <button className="btn btn--primary btn--sm" onClick={() => go("app")}>
              Launch demo
            </button>
          </div>
        ) : (
          <div className="nav__links">
            <button className="btn btn--ghost btn--sm" onClick={() => go("home")}>
              ← Back to overview
            </button>
          </div>
        )}
      </nav>

      {view === "home" ? (
        <Landing onLaunch={() => go("app")} health={health} />
      ) : (
        <main className="app-shell">
          <Analyzer />
        </main>
      )}
    </>
  );
}
