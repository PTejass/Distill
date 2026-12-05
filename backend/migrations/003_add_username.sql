-- 003_add_username.sql
-- Run this in Supabase -> SQL Editor

ALTER TABLE public.users
ADD COLUMN IF NOT EXISTS username VARCHAR(40);
