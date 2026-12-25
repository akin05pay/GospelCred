BEGIN;
-- Executar exclusivamente em projeto de homologação com Supabase Auth e Storage.
ALTER TABLE gc_private.profiles ADD COLUMN auth_id uuid GENERATED ALWAYS AS (id::uuid) STORED;
ALTER TABLE gc_private.profiles ADD CONSTRAINT gc_auth_fk FOREIGN KEY (auth_id) REFERENCES auth.users(id);
INSERT INTO storage.buckets(id,name,public) VALUES ('gc-staging-private','gc-staging-private',false)
ON CONFLICT (id) DO NOTHING;
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM storage.buckets WHERE id='gc-staging-private' AND public IS DISTINCT FROM false)
 THEN RAISE EXCEPTION 'Bucket inadequado'; END IF;
END $$;
COMMIT;
