import { configured, createUserClient } from "@/lib/supabase";
import CreatorOSStudio from "./CreatorOSStudio";
import "./creatoros.css";
import "./creatoros-overrides.css";

export const dynamic = "force-dynamic";
type Channel = { id:string; channel_id:string; display_name:string; connection_state:string };
type Video = { id:string; title:string; state:string; created_at:string; language:string; channel_id:string|null };

export default async function Studio() {
  let userEmail: string|null = null;
  let channels: Channel[] = [];
  let videos: Video[] = [];
  if (configured) {
    const client = await createUserClient();
    const { data: { user }, error } = await client!.auth.getUser();
    if (!error && user) {
      userEmail = user.email ?? null;
      // Supabase policies are owner-scoped: never import or request data from the
      // local CreatorOS database, the founder's OAuth files, or other tenants.
      const [channelResult, videoResult] = await Promise.all([
        client!.from("youtube_channels").select("id,channel_id,display_name,connection_state").limit(100),
        client!.from("video_projects").select("id,title,state,created_at,language,channel_id").order("created_at",{ascending:false}).limit(100)
      ]);
      if (!channelResult.error) channels = channelResult.data ?? [];
      if (!videoResult.error) videos = videoResult.data ?? [];
    }
  }
  return <CreatorOSStudio configured={configured} userEmail={userEmail} channels={channels} videos={videos}/>;
}
