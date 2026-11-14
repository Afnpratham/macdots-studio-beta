import Link from "next/link";
import { ArrowLeft, ArrowRight, CalendarClock, CheckCircle2, CircleDashed, Cloud, Database, Film, KeyRound, LockKeyhole, ShieldCheck, Youtube } from "lucide-react";
import { configured, createUserClient } from "@/lib/supabase";
import type { User } from "@supabase/supabase-js";
export const dynamic = "force-dynamic";
export default async function Studio() {
 let user: User | null = null;
 let channels: Array<{id:string;display_name:string;channel_id:string;connection_state:string}> = [];
 if (configured) {
  const api = await createUserClient();
  const { data } = await api!.auth.getUser();
  user = data.user;
  if (user) {
    const response = await api!.from("youtube_channels")
      .select("id,display_name,channel_id,connection_state").limit(20);
    channels = response.data ?? [];
  }
 }
 return <div className="studio-page shell">
   <header className="nav"><Link className="brand" href="/"><span className="brand-icon" aria-hidden="true"><span className="macdot"/><span className="macdot"/><span className="macdot"/><span className="macdot"/></span>macdots<span className="brand-muted">.studio</span></Link><Link href="/" className="nav-link"><ArrowLeft size={15}/> Overview</Link></header>
   <div className="studio-head"><span className="eyebrow"><span className="pulse"/> OWNER-ONLY EARLY ACCESS</span><h1>Studio <em>workspace.</em></h1><p>Private launch readiness. Customer content remains isolated and unavailable until authentication and storage are configured.</p></div>
   <div className="studio-layout">
     <section className="studio-panel">
       <div className="panel-heading"><div><span className="overline">CONNECTION READINESS</span><h2>Launch checklist</h2></div><span className="state waiting"><CircleDashed size={14}/> In progress</span></div>
       <div className="check-row"><span className="check-icon success"><CheckCircle2 size={19}/></span><div><strong>Private website</strong><p>Hosted on Vercel with deployment protection.</p></div><span className="state completed">Configured</span></div>
       <div className="check-row"><span className={"check-icon "+(configured?"success":"")}><Database size={19}/></span><div><strong>Dedicated identity & data</strong><p>{configured?"Supabase project configured. Sign in to access your isolated workspace.":"Awaiting a new Supabase project; no existing customer database reused."}</p></div><span className={"state "+(configured?"completed":"waiting")}>{configured?"Configured":"Not connected"}</span></div>
       <div className="check-row"><span className="check-icon"><Youtube size={19}/></span><div><strong>Multiple YouTube channels</strong><p>Separate OAuth connections per channel; encrypted credentials in cloud backend.</p></div><span className="state waiting">Pending</span></div>
       <div className="check-row"><span className="check-icon"><Cloud size={19}/></span><div><strong>Private media storage</strong><p>Tenant-scoped buckets and signed playback links.</p></div><span className="state waiting">Pending</span></div>
       <div className="check-row"><span className="check-icon"><Film size={19}/></span><div><strong>Video workers</strong><p>Dedicated render workers, queue and quality checks—not serverless video renders.</p></div><span className="state waiting">Pending</span></div>
       <div className="check-row"><span className="check-icon"><CalendarClock size={19}/></span><div><strong>Publishing & billing</strong><p>Customer authorization and verified video receipts required.</p></div><span className="state waiting">Disabled</span></div>
     </section>
     <aside className="side-panels">
       <div className="studio-panel dark-panel"><div className="panel-icon"><KeyRound size={22}/></div><h2>{user ? "Signed in" : configured ? "Sign in securely" : "No customer data yet"}</h2><p>{user ? `You are authenticated as ${user.email ?? "a creator"}.` : configured ? "Use your Google identity to access the creator workspace. This is separate from YouTube upload permissions." : "The site is protected for internal review. Customer signup will activate only after the dedicated database is connected."}</p>{!user&&configured?<a href="/api/auth/login" className="button-white">Sign in with Google <ArrowRight size={16}/></a>:null}</div>
       <div className="studio-panel"><div className="panel-heading"><div><span className="overline">CHANNELS</span><h3>Connected YouTube</h3></div><Youtube size={20}/></div>{channels.length>0?channels.map(c=><p key={c.id} className="connected-channel">{c.display_name} · {c.connection_state}</p>):<div className="empty"><LockKeyhole size={23}/><p>None connected yet</p><small>Secure channel onboarding opens after backend validation.</small></div>}</div>
       <div className="studio-panel disclaimer"><ShieldCheck size={19}/><p>Publishing is intentionally disabled in this private beta shell. Your original Mac-based CreatorOS account, videos and scheduled uploads are untouched.</p></div>
     </aside>
   </div>
 </div>;
}
