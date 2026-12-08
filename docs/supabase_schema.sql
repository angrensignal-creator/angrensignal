-- AngrenSignal: схема таблицы reports для Supabase (Postgres)
-- Выполнить в Supabase Dashboard -> SQL Editor -> New query

create table if not exists reports (
  id bigint generated always as identity primary key,
  user_id bigint not null,
  category text not null check (category in ('light', 'water', 'gas', 'heating', 'other')),
  latitude double precision not null,
  longitude double precision not null,
  status text not null default 'unconfirmed' check (status in ('unconfirmed', 'confirmed', 'resolved', 'expired')),
  created_at timestamptz not null default now(),
  confirmed_at timestamptz,
  resolved_at timestamptz
);

create index if not exists reports_category_status_idx on reports (category, status);
create index if not exists reports_user_id_idx on reports (user_id);
create index if not exists reports_created_at_idx on reports (created_at);

-- Включаем Row Level Security
alter table reports enable row level security;

-- Публичный read-only доступ для сайта (анонимный ключ anon может только читать)
create policy "Public read access" on reports
  for select
  using (true);

-- Запись/обновление делает только бот через service_role ключ,
-- который по умолчанию обходит RLS, поэтому отдельная policy для записи не нужна.
-- Важно: в .env сайта (web/) используйте anon-ключ, а не service_role!

-- Миграция: push-уведомления по радиусу (выполнить дополнительно в SQL Editor)

alter table reports add column if not exists notified boolean not null default false;

create table if not exists subscriptions (
  id bigint generated always as identity primary key,
  user_id bigint not null unique,
  latitude double precision not null,
  longitude double precision not null,
  radius_meters integer not null default 500,
  created_at timestamptz not null default now()
);

create index if not exists subscriptions_user_id_idx on subscriptions (user_id);

alter table subscriptions enable row level security;
-- Нет публичных policy — таблица доступна только боту через service_role ключ.

-- Миграция: второй источник данных — репорты, пришедшие не от пользователя бота,
-- а распарсенные из паблик-каналов коммунальных служб (ещё не реализован парсер,
-- но поле уже нужно для UI карты).
alter table reports add column if not exists source text not null default 'bot'
  check (source in ('bot', 'channel'));

-- Миграция: официальные источники (каналы/группы ЖКХ) и их объявления.
-- Регистрация источника делается командой бота /register_source (см. bot/handlers.py),
-- после чего каждое новое сообщение из этого чата сохраняется как объявление —
-- без привязки к карте (пересылается "как есть", без геопарсинга).

create table if not exists source_channels (
  id bigint generated always as identity primary key,
  chat_id bigint not null unique,
  label text not null,
  created_at timestamptz not null default now()
);

alter table source_channels enable row level security;
-- Нет публичных policy — таблица доступна только боту через service_role ключ.

create table if not exists announcements (
  id bigint generated always as identity primary key,
  source_label text not null,
  text text not null,
  posted_at timestamptz not null default now()
);

create index if not exists announcements_posted_at_idx on announcements (posted_at);

alter table announcements enable row level security;

create policy "Public read access" on announcements
  for select
  using (true);

-- Миграция: двуязычные объявления (узбекский перевод рядом с оригиналом) и
-- геопарсинг постов из официальных источников в точки на карте (bot/geocode.py,
-- userbot/geocode.py). Перевод делается автоматически при сохранении поста —
-- см. bot/translate.py; при сбое перевода text_uz остаётся пустым, и сайт
-- показывает только оригинальный текст.

alter table announcements add column if not exists text_uz text;
