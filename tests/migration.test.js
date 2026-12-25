import {PGlite} from '@electric-sql/pglite';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import assert from 'node:assert/strict';
test('migração isolada, RLS e auditoria',async()=>{
 const db=new PGlite();
 try{
 await db.exec('create role gc_portal_staging;create role anon; create role authenticated; create schema auth; create table auth.users(id uuid primary key);create schema storage;create table storage.buckets(id text primary key,name text,public boolean);')
 for(const f of ['001_private','002_supabase','003_portal'])await db.exec(await readFile('migrations/'+f+'.sql','utf8'));
 const {rows}=await db.query("select relname,relrowsecurity from pg_class where relnamespace='gc_private'::regnamespace and relkind='r'");
 assert.ok(rows.length>=7&&rows.every(x=>x.relrowsecurity));
 await assert.rejects(db.exec("delete from gc_private.audit"));
 assert.equal((await db.query('select public from storage.buckets')).rows[0].public,false);
 await db.exec("insert into auth.users values ('00000000-0000-4000-8000-000000000001'); set role gc_portal_staging; insert into gc_private.profiles(id) values ('00000000-0000-4000-8000-000000000001'); update gc_private.profiles set name='Teste'");
 assert.equal((await db.query('select name from gc_private.profiles')).rows[0].name,'Teste');
 assert.equal((await db.query("select has_table_privilege('gc_private.memberships','INSERT') or has_table_privilege('gc_private.audit','UPDATE') or has_table_privilege('gc_private.profiles','DELETE') as elevated")).rows[0].elevated,false);
 await db.exec("reset role");
 for(const role of ['anon','authenticated']){
 await db.exec('set role '+role);
 await assert.rejects(db.exec("select * from gc_private.profiles"));
 await assert.rejects(db.exec("insert into gc_private.memberships default values"));
 await db.exec("reset role");
 }
 }finally{await db.close()}
});
