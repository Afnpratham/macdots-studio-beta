import Link from "next/link";
import { ArrowRight, AudioLines, CheckCircle2, Clapperboard, Film, LockKeyhole, Play, ShieldCheck, WandSparkles } from "lucide-react";
import { configured } from "@/lib/supabase";
const features = [
  { icon: <Clapperboard size={19}/>, title: "Production studio", text: "From idea to a researched script and polished short-form edit." },
  { icon: <AudioLines size={19}/>, title: "Narration & captions", text: "Expressive voice tracks, timing, and readable captions." },
  { icon: <Film size={19}/>, title: "Multi-channel workspace", text: "Different brand profiles, release calendars and audiences." },
  { icon: <ShieldCheck size={19}/>, title: "Quality-first publishing", text: "Review sources, rights, and exact-video approval before release." }
];
export default function Home() {
 return <div className="site">
  <header className="nav shell">
    <Link className="brand" href="/"><span className="brand-icon" aria-hidden="true"><span className="macdot"/><span className="macdot"/><span className="macdot"/><span className="macdot"/></span><span>macdots<span className="brand-muted">.studio</span></span></Link>
    <div className="nav-right"><span className="private-label"><LockKeyhole size={13}/> Private beta</span><Link href="/studio" className="nav-link">Open studio <ArrowRight size={14}/></Link></div>
  </header>
  <main className="shell">
    <section className="hero">
      <div className="eyebrow"><span className="pulse"/> THE FRIENDLIER WAY TO CREATE</div>
      <h1>Make content you’re<br/><em>proud to publish.</em></h1>
      <p className="hero-sub">Your creative team for research-backed videos, expressive narration, beautiful edits and thoughtful publishing. All in one calm workspace.</p>
      <div className="actions">
        <Link className="primary" href="/studio"><WandSparkles size={17}/> Explore private studio <ArrowRight size={16}/></Link>
        <span className="helper"><CheckCircle2 size={15}/> Early-stage access only</span>
      </div>
      <div className="hero-preview" aria-label="Illustration of production workflow, not a live analytics dashboard">
        <div className="preview-top"><span><i className="dot"/><i className="dot"/><i className="dot"/></span><span>MacDots / Creative workspace</span><span className="preview-tag">PRODUCT PREVIEW</span></div>
        <div className="preview-body">
          <aside className="mock-side"><div className="mock-logo">a.</div><div className="mock-side-active">◫</div><div>▣</div><div>◷</div><div>◈</div></aside>
          <div className="mock-main"><div className="tiny-title">A CREATIVE STUDIO, NOT ANOTHER TOOL</div>
          <h3>Every great video starts somewhere.</h3><p>One thoughtful workflow, from the first idea to the final frame.</p>
          <div className="mock-track">
            {["Discover","Script","Visuals","Voice","Review","Publish"].map((step,i)=><div className="mock-step" key={step}><span className={i<4?"step-on":""}>{i<4?"✓":i+1}</span><small>{step}</small></div>)}
          </div>
          <div className="mock-video"><div className="video-icon"><Play size={23} fill="currentColor"/></div><div><b>Make every second worth watching</b><p>Research → Storytelling → Original visual direction</p></div><span className="time-pill">9:16</span></div>
          </div>
        </div>
        <div className="preview-bottom"><span><span className="status-dot"/> Brand-first production</span><span>Editorial control built in</span></div>
      </div>
    </section>
    <section className="features"><div><span className="overline">ONE FRIENDLY WORKSPACE</span><h2>From the spark of an idea<br/>to the video they remember.</h2></div><div className="feature-grid">{features.map(f=><article key={f.title} className="feature"><div className="feature-icon">{f.icon}</div><h3>{f.title}</h3><p>{f.text}</p></article>)}</div></section>
    <section className="launch-box"><div><span className="overline">PRIVATE CLOUD BETA</span><h2>Building something good takes care.</h2><p>The hosted studio is being connected to dedicated tenant-isolated storage and YouTube authentication. Until verification is complete, publishing and billing remain disabled.</p></div><Link className="secondary" href="/studio">View setup status <ArrowRight size={17}/></Link></section>
  </main>
  <footer className="shell"><span>© 2026 MacDots Studio. Private beta.</span><span>{configured ? "Identity provider configured" : "Customer sign-in not yet enabled"} · No live creator data exposed</span></footer>
 </div>;
}
