import { Link } from "react-router-dom";
import { BrandLogo } from "../components/AppShell";
import { BotIcon, ShieldCheckIcon, TargetIcon } from "../components/Icons";

export default function Landing() {
  return (
    <div className="landing">
      <header className="landing-nav">
        <Link to="/" style={{ color: "inherit" }}>
          <BrandLogo />
        </Link>
        <nav className="landing-nav-links">
          <a href="#features">Features</a>
          <a href="#features">How It Works</a>
          <Link to="/dashboard">History</Link>
        </nav>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <Link to="/settings" className="btn btn-ghost btn-sm">
            Settings
          </Link>
          <Link to="/new" className="btn btn-primary btn-sm">
            Get Started
          </Link>
        </div>
      </header>

      <section className="landing-hero">
        <div>
          <h1 className="landing-headline">
            Challenge your idea.
            <br />
            Discover the <span className="text-gradient">evidence.</span>
          </h1>
          <p className="landing-copy">
            An AI-powered adversarial debate platform that helps you explore multiple perspectives,
            challenge assumptions with real web sources, and reach a well-reasoned conclusion.
          </p>
          <div className="landing-ctas">
            <Link to="/new" className="btn btn-primary" style={{ padding: "13px 26px", fontSize: 15 }}>
              Start a Debate →
            </Link>
            <Link to="/dashboard" className="btn btn-secondary" style={{ padding: "13px 22px", fontSize: 15 }}>
              View History
            </Link>
          </div>
        </div>

        <div className="landing-visual">
          <img
            src="/images/hero-statue.jpg"
            alt="Glowing classical marble statue representing reasoned debate"
            onError={(e) => {
              (e.currentTarget as HTMLImageElement).style.display = "none";
            }}
          />
        </div>
      </section>

      <div className="landing-wave" />

      <footer id="features" className="landing-features">
        <div className="landing-features-inner">
          <div>
            <div className="landing-feature-icon">
              <BotIcon width={24} height={24} />
            </div>
            <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 4 }}>AI Debates</div>
            <div style={{ color: "var(--text-secondary)", fontSize: 13 }}>
              Supporter vs Opposer agents across multiple rounds
            </div>
          </div>
          <div>
            <div className="landing-feature-icon">
              <ShieldCheckIcon width={24} height={24} />
            </div>
            <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 4 }}>Evidence-Driven</div>
            <div style={{ color: "var(--text-secondary)", fontSize: 13 }}>
              3-gate server verification backed by real sources
            </div>
          </div>
          <div>
            <div className="landing-feature-icon">
              <TargetIcon width={24} height={24} />
            </div>
            <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 4 }}>Clear Conclusion</div>
            <div style={{ color: "var(--text-secondary)", fontSize: 13 }}>
              Calibrated verdict, scoreboard, and cheapest next test
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
