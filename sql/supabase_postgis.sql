-- Reef Bleaching Watch PH — Supabase / PostGIS schema
-- Apply in the Supabase SQL editor or with the Supabase CLI.
-- Public conservation layers are readable by anon; writes stay with the service role.

create extension if not exists postgis;

create table if not exists public.reef_sites (
    site_id text primary key,
    name text not null,
    region text not null,
    province text not null,
    municipality text,
    mpa_status text,
    latitude double precision not null,
    longitude double precision not null,
    mmm_c numeric(5, 2) not null,
    notes text,
    data_status text not null default 'synthetic_sample',
    geom geography(point, 4326) not null,
    created_at timestamptz not null default now(),
    constraint reef_sites_latitude_chk check (latitude between -90 and 90),
    constraint reef_sites_longitude_chk check (longitude between -180 and 180)
);

create table if not exists public.pipeline_runs (
    id bigint generated always as identity primary key,
    started_at timestamptz not null default now(),
    finished_at timestamptz,
    status text not null,
    sites_ingested integer not null default 0,
    observations_ingested integer not null default 0,
    alerts_written integer not null default 0,
    source_sites text,
    source_observations text,
    notes text
);

create table if not exists public.observations (
    id bigint generated always as identity primary key,
    site_id text not null references public.reef_sites(site_id) on delete cascade,
    observed_at date not null,
    sst_c numeric(5, 2) not null,
    mmm_c numeric(5, 2) not null,
    hotspot_c numeric(5, 2) not null,
    dhw_c_weeks numeric(6, 2) not null,
    cadence text not null default 'weekly',
    source text not null,
    data_status text not null default 'synthetic_sample',
    geom geography(point, 4326),
    unique (site_id, observed_at)
);

create table if not exists public.alert_events (
    id bigint generated always as identity primary key,
    site_id text not null references public.reef_sites(site_id) on delete cascade,
    observed_at date not null,
    sst_c numeric(5, 2) not null,
    hotspot_c numeric(5, 2) not null,
    dhw_c_weeks numeric(6, 2) not null,
    alert_level text not null,
    alert_label text not null,
    effect text not null,
    pipeline_run_id bigint references public.pipeline_runs(id),
    created_at timestamptz not null default now(),
    unique (site_id, observed_at),
    constraint alert_events_level_chk check (
        alert_level in (
            'no_stress',
            'bleaching_watch',
            'bleaching_warning',
            'alert_level_1',
            'alert_level_2',
            'alert_level_3',
            'alert_level_4',
            'alert_level_5'
        )
    )
);

create table if not exists public.advisory_logs (
    id bigint generated always as identity primary key,
    created_at timestamptz not null default now(),
    site_id text references public.reef_sites(site_id) on delete set null,
    question text not null,
    answer text not null,
    provider text not null
);

create index if not exists reef_sites_geom_gix on public.reef_sites using gist (geom);
create index if not exists observations_site_id_idx on public.observations (site_id);
create index if not exists observations_observed_at_idx on public.observations (observed_at);
create index if not exists observations_geom_gix on public.observations using gist (geom);
create index if not exists alert_events_site_id_idx on public.alert_events (site_id);
create index if not exists alert_events_alert_level_idx on public.alert_events (alert_level);
create index if not exists alert_events_observed_at_idx on public.alert_events (observed_at);
create index if not exists alert_events_pipeline_run_id_idx on public.alert_events (pipeline_run_id);
create index if not exists advisory_logs_site_id_idx on public.advisory_logs (site_id);

create or replace view public.latest_site_status
with (security_invoker = true) as
select
    s.site_id,
    s.name,
    s.region,
    s.province,
    s.latitude,
    s.longitude,
    s.geom,
    o.observed_at,
    o.sst_c,
    o.hotspot_c,
    o.dhw_c_weeks,
    a.alert_level,
    a.alert_label,
    a.effect
from public.reef_sites s
left join lateral (
    select *
    from public.observations obs
    where obs.site_id = s.site_id
    order by obs.observed_at desc
    limit 1
) o on true
left join public.alert_events a
    on a.site_id = s.site_id
   and a.observed_at = o.observed_at;

alter table public.reef_sites enable row level security;
alter table public.observations enable row level security;
alter table public.alert_events enable row level security;
alter table public.pipeline_runs enable row level security;
alter table public.advisory_logs enable row level security;

drop policy if exists reef_sites_public_read on public.reef_sites;
create policy reef_sites_public_read
    on public.reef_sites
    for select
    to anon, authenticated
    using (true);

drop policy if exists observations_public_read on public.observations;
create policy observations_public_read
    on public.observations
    for select
    to anon, authenticated
    using (true);

drop policy if exists alert_events_public_read on public.alert_events;
create policy alert_events_public_read
    on public.alert_events
    for select
    to anon, authenticated
    using (true);

-- pipeline_runs and advisory_logs stay private to the service role.

grant usage on schema public to anon, authenticated;
grant select on public.reef_sites, public.observations, public.alert_events, public.latest_site_status
    to anon, authenticated;

comment on table public.reef_sites is
    'Philippine coral reef monitoring sites. Sample rows in the MVP are synthetic.';
comment on table public.observations is
    'SST, HotSpot, and DHW observations ingested from GeoJSON or tabular sources.';
comment on table public.alert_events is
    'NOAA CRW-style bleaching heat-stress classifications produced by the alert pipeline.';
