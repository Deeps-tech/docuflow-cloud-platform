-- Run this in Supabase Dashboard > SQL Editor.
-- The API creates its own users/documents tables on startup.
-- Create a PRIVATE Storage bucket named documents (15 MB file limit).
-- Keep the service-role key exclusively in Render environment variables.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('documents', 'documents', false, 15728640, array['application/pdf','image/png','image/jpeg'])
on conflict (id) do update set public=false, file_size_limit=15728640,
allowed_mime_types=array['application/pdf','image/png','image/jpeg'];
