-- Apply only to a dedicated MacDots project database; never reuse an unrelated production database.
create extension if not exists pgcrypto;
create table public.workspaces (
 id uuid primary key default gen_random_uuid(),
 owner_id uuid not null references auth.users(id) on delete cascade,
 name text not null check(length(name) between 1 and 120),
 created_at timestamptz not null default now()
);
create table public.workspace_members (
 workspace_id uuid not null references public.workspaces(id) on delete cascade,
 user_id uuid not null references auth.users(id) on delete cascade,
 role text not null check (role in ('owner','editor','viewer')),
 primary key (workspace_id,user_id)
);
create table public.youtube_channels (
 id uuid primary key default gen_random_uuid(),
 workspace_id uuid not null references public.workspaces(id) on delete cascade,
 channel_id text not null,
 display_name text not null,
 language text not null default 'en',
 connection_state text not null default 'pending' check (connection_state in ('pending','connected','expired','disconnected')),
 -- OAuth secrets are NOT stored in this public table.
 credentials_secret_ref text,
 connected_at timestamptz,
 unique(workspace_id,channel_id)
);
create table public.video_projects (
 id uuid primary key default gen_random_uuid(),
 workspace_id uuid not null references public.workspaces(id) on delete cascade,
 channel_id uuid references public.youtube_channels(id) on delete set null,
 created_by uuid not null references auth.users(id),
 title text not null,
 state text not null default 'draft' check (state in ('draft','research','script','assets','narration','editing','qa','approval_required','approved','uploading','scheduled','published','rejected','failed')),
 language text not null default 'en',
 metadata jsonb not null default '{}'::jsonb,
 created_at timestamptz not null default now()
);
create table public.production_jobs (
 id uuid primary key default gen_random_uuid(),
 workspace_id uuid not null references public.workspaces(id) on delete cascade,
 project_id uuid not null references public.video_projects(id) on delete cascade,
 kind text not null check(kind in ('research','script','assets','voice','render','qa','backup','upload','analytics')),
 state text not null default 'queued' check(state in ('queued','running','done','failed','cancelled')),
 attempts int not null default 0,
 created_at timestamptz not null default now()
);
create table public.media_assets (
 id uuid primary key default gen_random_uuid(),
 workspace_id uuid not null references public.workspaces(id) on delete cascade,
 project_id uuid not null references public.video_projects(id) on delete cascade,
 storage_key text not null,
 sha256 text,
 media_type text not null,
 source_url text,
 rights_status text,
 created_at timestamptz not null default now(),
 unique(workspace_id,storage_key)
);
create table public.publish_receipts (
 id uuid primary key default gen_random_uuid(),
 workspace_id uuid not null references public.workspaces(id) on delete cascade,
 project_id uuid not null references public.video_projects(id) on delete cascade,
 channel_id uuid not null references public.youtube_channels(id),
 youtube_video_id text unique,
 exact_video_sha256 text not null,
 scheduled_at timestamptz,
 status text not null check(status in ('uploading','scheduled','published','failed','reconcile_required')),
 approved_by uuid references auth.users(id),
 created_at timestamptz not null default now()
);
create table public.plan_entitlements (
 workspace_id uuid primary key references public.workspaces(id) on delete cascade,
 plan_key text not null default 'beta',
 max_channels int not null default 1,
 monthly_videos int not null default 0,
 billing_state text not null default 'disabled',
 updated_at timestamptz not null default now()
);
create index on public.youtube_channels(workspace_id);
create index on public.video_projects(workspace_id,created_at desc);
create index on public.production_jobs(state,created_at);
create index on public.publish_receipts(workspace_id,created_at desc);

alter table public.workspaces enable row level security;
alter table public.workspace_members enable row level security;
alter table public.youtube_channels enable row level security;
alter table public.video_projects enable row level security;
alter table public.production_jobs enable row level security;
alter table public.media_assets enable row level security;
alter table public.publish_receipts enable row level security;
alter table public.plan_entitlements enable row level security;

-- Ownership is the ONLY beta data access. Membership grants/invitations
-- remain disabled until cross-tenant security tests and backend approval.
create policy "owners see workspaces" on public.workspaces for select to authenticated
 using ((select auth.uid())=owner_id);
create policy "owners create workspaces" on public.workspaces for insert to authenticated
 with check ((select auth.uid())=owner_id);
create policy "owners update workspaces" on public.workspaces for update to authenticated
 using ((select auth.uid())=owner_id) with check ((select auth.uid())=owner_id);
create policy "members see own membership" on public.workspace_members for select to authenticated
 using ((select auth.uid())=user_id);

create policy "owners see channels" on public.youtube_channels for select to authenticated
 using(exists(select 1 from public.workspaces w where w.id=workspace_id and w.owner_id=(select auth.uid())));
create policy "owners see projects" on public.video_projects for select to authenticated
 using(exists(select 1 from public.workspaces w where w.id=workspace_id and w.owner_id=(select auth.uid())));
create policy "owners see jobs" on public.production_jobs for select to authenticated
 using(exists(select 1 from public.workspaces w where w.id=workspace_id and w.owner_id=(select auth.uid())));
create policy "owners see assets" on public.media_assets for select to authenticated
 using(exists(select 1 from public.workspaces w where w.id=workspace_id and w.owner_id=(select auth.uid())));
create policy "owners see receipts" on public.publish_receipts for select to authenticated
 using(exists(select 1 from public.workspaces w where w.id=workspace_id and w.owner_id=(select auth.uid())));
create policy "owners see entitlements" on public.plan_entitlements for select to authenticated
 using(exists(select 1 from public.workspaces w where w.id=workspace_id and w.owner_id=(select auth.uid())));

-- Deliberately no browser write policies for channel connections, queue jobs,
-- media, publishing receipts, or billing. All changes require a verified
-- backend identity, workspace ownership, exact-video QA, channel verification.
insert into storage.buckets(id,name,public,file_size_limit)
 values('macdots-private-media','macdots-private-media',false,1073741824)
 on conflict(id) do nothing;
-- No browser storage policies until signed upload routes are audited.
