#!/usr/bin/env python3
"""Read-only, bounded exact-text census of public Lab_Train candidate JSONL.

No historical training pack, acceptance record, grader or blind-eval material is opened.
Exact prompt equivalence is NOT semantic/source identity or held-out separation.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import stat
import sys
import unicodedata

MAX_FILE = 12 * 1024 * 1024
MAX_LINE = 128 * 1024
MAX_ROWS = 100000
MAX_COLLISION_SAMPLES = 10
REL_DIRS = ('candidates', 'mixed-topic-27b/candidates')

class AuditError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def strict_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise AuditError('DUPLICATE_JSON_KEY')
        out[key] = value
    return out


def no_constant(_):
    raise AuditError('NONFINITE_JSON')


def safe_name(value):
    if not isinstance(value, str) or not 0 < len(value) <= 240 or any(ord(c) < 32 for c in value):
        return False
    try:
        value.encode('utf-8')
    except UnicodeError:
        return False
    return True


def finite_json(value):
    if type(value) is float and not math.isfinite(value):
        raise AuditError('NONFINITE_JSON')
    if isinstance(value, list):
        for item in value:
            finite_json(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            finite_json(key)
            finite_json(item)


def prompt_of(row):
    if 'prompt' in row:
        return row['prompt'] if isinstance(row['prompt'], str) and row['prompt'].strip() else None
    messages = row.get('messages')
    if not isinstance(messages, list):
        return None
    users = [x.get('content') for x in messages if isinstance(x, dict) and x.get('role') == 'user']
    return users[0] if len(users) == 1 and isinstance(users[0], str) and users[0].strip() else None


def canonical_prompt(prompt):
    return ' '.join(unicodedata.normalize('NFKC', prompt).casefold().split())


def check_path(root, path):
    try:
        rel = path.relative_to(root)
    except ValueError:
        raise AuditError('PATH_OUTSIDE_ROOT') from None
    cursor = root
    for part in rel.parts:
        cursor = cursor / part
        try:
            mode = cursor.lstat().st_mode
        except OSError:
            raise AuditError('PATH_UNREADABLE') from None
        if stat.S_ISLNK(mode):
            raise AuditError('SYMLINK_REFUSED')
        if cursor == path and not stat.S_ISREG(mode):
            raise AuditError('NOT_REGULAR_FILE')
        if cursor != path and not stat.S_ISDIR(mode):
            raise AuditError('NOT_DIRECTORY')
    if path.stat().st_size > MAX_FILE:
        raise AuditError('FILE_TOO_LARGE')
    return rel.as_posix()


def files_at(root, candidate_dir=None):
    found=[]
    for rel in ((candidate_dir,) if candidate_dir is not None else REL_DIRS):
        folder=root/rel
        # A named subdirectory must not traverse a symlink in any ancestor.
        if candidate_dir is not None:
            cursor=root
            for part in Path(rel).parts:
                cursor=cursor/part
                try:
                    mode=cursor.lstat().st_mode
                except OSError:
                    raise AuditError('CANDIDATE_DIR_MISSING') from None
                if stat.S_ISLNK(mode):
                    raise AuditError('SYMLINK_REFUSED')
                if not stat.S_ISDIR(mode):
                    raise AuditError('CANDIDATE_ROOT_UNSAFE')
        if folder.is_symlink():
            raise AuditError('CANDIDATE_ROOT_UNSAFE')
        if not folder.exists():
            continue
        if not folder.is_dir():
            raise AuditError('CANDIDATE_ROOT_UNSAFE')
        for entry in folder.rglob('*'):
            if entry.is_symlink():
                raise AuditError('SYMLINK_REFUSED')
            if entry.suffix == '.jsonl':
                found.append(entry)
    return sorted(found, key=lambda x: str(x.relative_to(root)))


def explicit_scope(candidate_dir, chat_files, derived_files):
    """An exact, complete inventory within one candidate folder, never a glob skip."""
    if candidate_dir is None:
        if chat_files or derived_files:
            raise AuditError('SCOPE_REQUIRES_CANDIDATE_DIR')
        return None
    if not isinstance(candidate_dir, str) or not re.fullmatch(
            r'(?:candidates|mixed-topic-27b/candidates)/[A-Za-z0-9][A-Za-z0-9_.-]{0,120}',
            candidate_dir):
        raise AuditError('INVALID_CANDIDATE_DIR')
    if not 1 <= len(chat_files) <= 32 or len(derived_files) > 32:
        raise AuditError('INVALID_SCOPE_COUNT')
    name_re=r'[A-Za-z0-9][A-Za-z0-9_.-]{0,180}\.jsonl'
    chat=set()
    derived={}
    for name in chat_files:
        if not isinstance(name, str) or not re.fullmatch(name_re, name) or name in chat:
            raise AuditError('INVALID_CHAT_FILE_SELECTION')
        chat.add(name)
    for spec in derived_files:
        if not isinstance(spec, str) or '=' not in spec:
            raise AuditError('INVALID_DERIVED_FILE_SELECTION')
        name, sha = spec.split('=', 1)
        if (not re.fullmatch(name_re, name) or not re.fullmatch(r'[0-9a-f]{64}', sha)
                or name in chat or name in derived):
            raise AuditError('INVALID_DERIVED_FILE_SELECTION')
        derived[name]=sha
    return {'candidate_dir':candidate_dir, 'chat':chat, 'derived':derived}


def classified_paths(root, scope):
    all_paths=files_at(root, scope['candidate_dir'])
    available={}
    for path in all_paths:
        check_path(root,path)
        # Paths are exact basenames within the selected candidate directory;
        # never collapse two nested files sharing the same basename.
        rel=path.relative_to(root/scope['candidate_dir'])
        if len(rel.parts)!=1 or path.name in available:
            raise AuditError('NESTED_JSONL_UNCLASSIFIED')
        available[path.name]=path
    expected=scope['chat'] | set(scope['derived'])
    if expected-set(available):
        raise AuditError('SELECTED_JSONL_MISSING')
    if set(available)-expected:
        raise AuditError('UNCLASSIFIED_JSONL')
    return [available[name] for name in sorted(scope['chat'])], [
        (available[name],scope['derived'][name]) for name in sorted(scope['derived'])]


def read_derived(root, path, expected_sha, remaining):
    """Read and verify a deliberately non-chat evidence sidecar, not training."""
    rel=check_path(root,path)
    rows=0
    digest=hashlib.sha256()
    try:
        with path.open('rb') as inp:
            while True:
                raw=inp.readline(MAX_LINE+1)
                if not raw:
                    break
                if len(raw)>MAX_LINE:
                    raise AuditError('LINE_TOO_LARGE')
                digest.update(raw)
                rows+=1
                if rows>remaining:
                    raise AuditError('ROW_LIMIT')
                if not raw.endswith(b'\n'):
                    raise AuditError('MISSING_FINAL_NEWLINE')
                try:
                    data=json.loads(raw.decode('utf-8'), object_pairs_hook=strict_pairs,
                                    parse_constant=no_constant)
                except (ValueError,UnicodeError,RecursionError):
                    raise AuditError('INVALID_JSONL') from None
                if not isinstance(data,dict):
                    raise AuditError('INVALID_DERIVED_ROW')
                finite_json(data)
                if (not safe_name(data.get('group_id')) or any(
                        key in data for key in ('id','source_id','prompt','messages'))):
                    # Never skip a malformed CHAT candidate by relabelling it
                    # as "derived". Public evidence in this scope has group_id
                    # and intentionally lacks all chat message/ID fields.
                    raise AuditError('DERIVED_NOT_NONCHAT')
    except OSError:
        raise AuditError('FILE_UNREADABLE') from None
    if digest.hexdigest()!=expected_sha:
        raise AuditError('DERIVED_SHA256_MISMATCH')
    return {'path':rel,'bytes':path.stat().st_size,'sha256':digest.hexdigest(),
            'rows':rows,'classification':'derived_nonchat_not_training'}


def audit(root, scope=None):
    root = Path(root).absolute()
    if root.is_symlink() or not root.is_dir():
        raise AuditError('ROOT_UNSAFE')
    prompts = {}
    identifiers = {}
    samples = []
    files=[]
    identity_field_counts={'id':0,'source_id':0}
    total=0
    same_prompt=0
    same_id=0
    if scope is None:
        paths=files_at(root)
        derived=[]
    else:
        paths,derived=classified_paths(root,scope)
    for path in paths:
        rel=check_path(root,path)
        rows=0
        count_by_shape={'prompt':0,'messages':0}
        digest=hashlib.sha256()
        try:
            with path.open('rb') as inp:
                while True:
                    raw=inp.readline(MAX_LINE+1)
                    if not raw:
                        break
                    if len(raw)>MAX_LINE:
                        raise AuditError('LINE_TOO_LARGE')
                    digest.update(raw)
                    rows+=1
                    total+=1
                    if total>MAX_ROWS:
                        raise AuditError('ROW_LIMIT')
                    if not raw.endswith(b'\n'):
                        raise AuditError('MISSING_FINAL_NEWLINE')
                    try:
                        row=json.loads(raw.decode('utf-8'), object_pairs_hook=strict_pairs,
                                       parse_constant=no_constant)
                    except (ValueError, UnicodeError, RecursionError):
                        raise AuditError('INVALID_JSONL') from None
                    if not isinstance(row, dict):
                        raise AuditError('INVALID_ROW_ID')
                    finite_json(row)
                    id_field='id' if 'id' in row else 'source_id'
                    if not safe_name(row.get(id_field)):
                        raise AuditError('INVALID_ROW_ID')
                    identity_field_counts[id_field]+=1
                    prompt=prompt_of(row)
                    if not isinstance(prompt, str) or not prompt.strip() or '\0' in prompt:
                        raise AuditError('INVALID_PROMPT')
                    shape='prompt' if 'prompt' in row else 'messages'
                    count_by_shape[shape]+=1
                    try:
                        key=hashlib.sha256(canonical_prompt(prompt).encode('utf-8')).hexdigest()
                    except UnicodeError:
                        raise AuditError('INVALID_PROMPT_UTF8') from None
                    row_id=row[id_field]
                    if key in prompts:
                        same_prompt+=1
                        if len(samples)<MAX_COLLISION_SAMPLES:
                            samples.append({'type':'exact_normalized_prompt','first':prompts[key],
                                            'other':{'file':rel,'id':row_id},'prompt_sha256':key})
                    else:
                        prompts[key]={'file':rel,'id':row_id}
                    if row_id in identifiers:
                        same_id+=1
                        if len(samples)<MAX_COLLISION_SAMPLES:
                            samples.append({'type':'duplicate_id','first':identifiers[row_id],
                                            'other':{'file':rel,'id':row_id}})
                    else:
                        identifiers[row_id]={'file':rel,'id':row_id}
        except OSError:
            raise AuditError('FILE_UNREADABLE') from None
        files.append({'path':rel,'bytes':path.stat().st_size,'sha256':digest.hexdigest(),
                      'rows':rows,'input_shape_counts':count_by_shape})
    evidence=[]
    for path,expected_sha in derived:
        row=read_derived(root,path,expected_sha,MAX_ROWS-total-sum(x['rows'] for x in evidence))
        evidence.append(row)
    result={'schema':'lab.train-candidate-census.v1','status':'observed' if files else 'no_candidate_files',
            'scope':'public_candidate_jsonl_only' if scope is None else 'complete_explicit_candidate_dir_inventory',
            'files':files,'file_count':len(files),
            'rows':total,'distinct_normalized_prompt_strings':len(prompts),
            'exact_normalized_prompt_collisions':same_prompt,'distinct_row_id_strings':len(identifiers),
            'duplicate_row_ids':same_id,'identity_field_counts':identity_field_counts,
            'collision_examples':samples,
            'limits':{'max_file_bytes':MAX_FILE,'max_line_bytes':MAX_LINE,'max_rows':MAX_ROWS},
            'semantic_equivalence':'not_checked','full_selected_corpus_overlap':'not_checked',
            'private_holdout_overlap':'not_checked','candidate_admission':'not_granted'}
    if scope is not None:
        result.update(candidate_dir=scope['candidate_dir'],
                      all_jsonl_classified=True,
                      classified_file_count=len(files)+len(evidence),
                      derived_nonchat_files=evidence,derived_nonchat_rows=sum(x['rows'] for x in evidence),
                      selected_chat_files=[x['path'] for x in files],
                      classification='selected_chat_and_hash_pinned_nonchat_sidecars',
                      quality_verdict='metadata_and_exact_text_only_no_admission')
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',default='.',help='Lab_Train checkout root')
    parser.add_argument('--fail-on-collision',action='store_true')
    parser.add_argument('--candidate-dir',
                        help='Exact candidate subdirectory, relative to checkout root')
    parser.add_argument('--chat-file',action='append',default=[],
                        help='Exact chat JSONL basename in --candidate-dir; repeat')
    parser.add_argument('--derived-file',action='append',default=[],
                        help='Exact derived non-chat basename=sha256; repeat, no wildcard')
    args=parser.parse_args(argv)
    try:
        scope=explicit_scope(args.candidate_dir,args.chat_file,args.derived_file)
        result=audit(Path(args.root),scope)
    except AuditError as exc:
        print(json.dumps({'schema':'lab.train-candidate-census.v1','status':'refused',
                          'reason':exc.code,'candidate_admission':'not_granted'}))
        return 2
    print(json.dumps(result,sort_keys=True,ensure_ascii=False))
    if args.fail_on_collision and (result['exact_normalized_prompt_collisions'] or result['duplicate_row_ids']):
        return 3
    return 0

if __name__=='__main__':
    sys.exit(main())
