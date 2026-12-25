import {PGlite} from '@electric-sql/pglite';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import assert from 'node:assert/strict';
test('migração isolada, RLS e auditoria',async()=>{
 const db=new PGlite();
 try{
 await db.exec('create role anon; create role authenticated; create schema auth; create table auth.users(id uuid primary key);create schema storage;create table storage.buckets(id text primary key,name text,public boolean);')
 for(const f of ['001_private','002_supabase'])await db.exec(await readFile('migrations/'+f+'.sql','utf8'));
 const {rows}=await db.query("select relname,relrowsecurity from pg_class where relnamespace='gc_private'::regnamespace and relkind='r'");
 assert.ok(rows.length>=7&&rows.every(x=>x.relrowsecurity));
 await assert.rejects(db.exec("delete from gc_private.audit"));
 assert.equal((await db.query('select public from storage.buckets')).rows[0].public,false);
 for(const role of ['anon','authenticated']){
 await db.exec('set role '+role);
 await assert.rejects(db.exec("select * from gc_private.profiles"));
 await assert.rejects(db.exec("insert into gc_private.memberships default values"));
 await db.exec("reset role");
 }
 }finally{await db.close()}
});
