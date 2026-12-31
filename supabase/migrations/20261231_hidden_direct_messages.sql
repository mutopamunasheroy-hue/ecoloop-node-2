create table if not exists public.hidden_direct_messages (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  message_id uuid not null references public.direct_messages(id) on delete cascade,
  created_at timestamptz not null default now(),
  unique (user_id, message_id)
);

alter table public.hidden_direct_messages enable row level security;

drop policy if exists "Users manage their own hidden direct messages"
on public.hidden_direct_messages;

create policy "Users manage their own hidden direct messages"
on public.hidden_direct_messages
for all
to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

drop policy if exists "Senders can delete their own direct messages"
on public.direct_messages;

create policy "Senders can delete their own direct messages"
on public.direct_messages
for delete
to authenticated
using (auth.uid() = sender_id);
