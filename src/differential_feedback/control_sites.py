"""Source-bound, data-only control edits for a byte-identical frozen target.

Opt-in: legacy binding constructors and wire formats are unchanged. Inline sites
never include an assertion, a complete child program, or a docstring. Semantic
validity still requires the existing contrast checks and execution/review.
"""
from __future__ import annotations

import ast
from hashlib import sha256
from .binding_control import _bindings, _bounded_literal, _splice, _value
from .control_contrast import _parse, _embedded
from .candidate import parse_candidate_object, TargetCandidate
from .quality_policy import validate_pair_v20, validate_target_v29


def _program(value):
    embedded=_embedded(value)
    if embedded is not None:return embedded
    if isinstance(value,bytes):
        try:value=value.decode('utf-8')
        except UnicodeError:return None
    if not isinstance(value,str):return None
    try:tree=_parse(value)
    except (SyntaxError,ValueError):return None
    return tree if any(not isinstance(n,ast.Expr) for n in tree.body) else None


def _sites(source, prefix=(), containers=(), depth=0, root_hash=None):
    if not isinstance(source,str) or not 0<len(source)<=20000 or depth>4:
        raise ValueError('control site source bounds')
    root_hash=root_hash or sha256(source.encode()).hexdigest()
    tree=_parse(source);parents={child:node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    result=[]
    for node in ast.walk(tree):
        if not isinstance(node,(ast.Constant,ast.UnaryOp)):
            continue
        if isinstance(parents.get(node),ast.UnaryOp):continue
        try:value=ast.literal_eval(node)
        except (ValueError,TypeError):continue
        if not _bounded_literal(value):continue
        ancestors=[];current=node
        while current in parents:
            current=parents[current];ancestors.append(current)
        if any(isinstance(p,ast.Assert) for p in ancestors):continue
        if any(isinstance(p,ast.Call) and isinstance(p.func,ast.Attribute)
               and p.func.attr in {'raises','warns'} for p in ancestors):continue
        if isinstance(parents.get(node),ast.Expr):continue  # Docstrings/standalone code.
        embedded=_program(value)
        if embedded is not None:
            parent=parents.get(node)
            if isinstance(parent,ast.Assign) and len(parent.targets)==1 and isinstance(parent.targets[0],ast.Name):
                text=value.decode('utf-8') if isinstance(value,bytes) else value
                result.extend(_sites(text,(*prefix,parent.targets[0].id),(*containers,(source,node,type(value))),depth+1,root_hash))
            continue  # Never replace a complete program as data.
        if node.lineno!=node.end_lineno:continue
        # Interpolated string fragments are not independent scalar operands.
        if any(isinstance(p,ast.JoinedStr) for p in ancestors):continue
        key='/'.join(prefix)+':'+str(node.lineno)+':'+str(node.col_offset)+':'+sha256(source.encode()).hexdigest()+':'+root_hash
        selector='@literal:'+sha256(key.encode()).hexdigest()[:24]
        result.append((selector,source,node,value,containers))
        if len(result)>256:raise ValueError('control site count')
    return result


def _path_site(inner,node):
    tree=_parse(inner);parents={child:parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    matches=[n for n in ast.walk(tree) if isinstance(n,ast.Constant) and (n.lineno,n.col_offset)==(node.lineno,node.col_offset)]
    if len(matches)!=1:return False
    actual=matches[0];path=parents.get(actual);method=parents.get(path);call=parents.get(method)
    if not (isinstance(path,ast.BinOp) and isinstance(path.op,ast.Div) and path.right is actual
            and isinstance(method,ast.Attribute) and method.attr in {'write_text','write_bytes','mkdir'}
            and isinstance(call,ast.Call) and call.func is method):return False
    if not any(isinstance(n,ast.arg) and n.arg=='tmp_path' for n in ast.walk(tree)):return False
    stores={}
    for n in ast.walk(tree):
        if isinstance(n,ast.Name) and isinstance(n.ctx,(ast.Store,ast.Del)):stores.setdefault(n.id,[]).append(n)
    assignments={n.targets[0].id:n.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
    def rooted(n,seen=()):
        if len(seen)>8:return False
        if isinstance(n,ast.Name):
            if n.id=='tmp_path':return n.id not in stores
            return n.id not in seen and len(stores.get(n.id,[]))==1 and n.id in assignments and rooted(assignments[n.id],(*seen,n.id))
        return isinstance(n,ast.BinOp) and isinstance(n.op,ast.Div) and rooted(n.left,seen) and isinstance(n.right,ast.Constant) and isinstance(n.right.value,str)
    return rooted(path.left)


def _component(value):
    return isinstance(value,str) and 0<len(value)<=255 and value not in {'.','..'} and not any(c in value for c in '/\\\x00\r\n')


def _normalized_path_pair(pair,selected,replacement):
    _,inner,node,old,containers=selected
    if not _path_site(inner,node) or not _component(old) or not _component(replacement):
        raise ValueError('path_component requires one temporary-path creation filename')
    name='_control_path_'+sha256(inner.encode()).hexdigest()[:16]
    if any(isinstance(n,ast.Name) and n.id==name for n in ast.walk(_parse(inner))):raise ValueError('path projection name collision')
    def project(value):
        tree=_parse(inner)
        class Replace(ast.NodeTransformer):
            def visit_Constant(self,n):
                return ast.copy_location(ast.Name(id=name,ctx=ast.Load()),n) if (n.lineno,n.col_offset)==(node.lineno,node.col_offset) else n
        tree=Replace().visit(tree)
        pos=0
        while pos<len(tree.body) and (isinstance(tree.body[pos],ast.ImportFrom) and tree.body[pos].module=='__future__'
                or pos==0 and isinstance(tree.body[pos],ast.Expr) and isinstance(tree.body[pos].value,ast.Constant) and isinstance(tree.body[pos].value.value,str)):
            pos+=1
        tree.body.insert(pos,ast.Assign(targets=[ast.Name(id=name,ctx=ast.Store())],value=ast.Constant(value=value)))
        text=ast.unparse(ast.fix_missing_locations(tree))
        for parent,container,kind in reversed(containers):text=_splice(parent,container,text.encode('utf-8') if kind is bytes else text)
        return text
    return {**pair,'target_test':project(old),'control_test':project(replacement)}


def catalog(source,*,path_inputs=False):
    """Deterministic selection menu; IDs never resolve against another source."""
    if not isinstance(source,str) or not 0<len(source)<=20000:raise ValueError('target bounds')
    named=[b for b in _bindings(source) if _program(b[3]) is None]
    from .ini_control import ini_binding,ini_values
    ini_names=set()
    for node in ast.walk(_parse(source)):
        if not isinstance(node,ast.Assign) or len(node.targets)!=1 or not isinstance(node.targets[0],ast.Name):continue
        name=node.targets[0].id
        try:
            literal=ini_binding(source,name);ini_values(literal.value)
        except (ValueError,TypeError,KeyError):continue
        ini_names.add(name)
        if not any(b[0]==name for b in named):named.append((name,source,literal,literal.value,()))
    counts={b[0]:sum(x[0]==b[0] for x in named) for b in named}
    chosen=[b for b in named if counts[b[0]]==1][:16]
    spans={(b[1],b[2].lineno,b[2].col_offset) for b in chosen}
    sites=[s for s in _sites(source) if (s[1],s[2].lineno,s[2].col_offset) not in spans]
    chosen+=(sites[:32-len(chosen)])
    return [{'binding':b[0],'literal_type':type(b[3]).__name__,
             'literal_repr':repr(b[3])[:160],'line':b[2].lineno,
             'source_excerpt':ast.get_source_segment(b[1],b[2])[:160],
             'context_excerpt':b[1].splitlines()[b[2].lineno-1][:240],
             'recommended_literal_type':'pytest_ini' if b[0] in ini_names else 'path_component' if path_inputs and b[0].startswith('@literal:') and _component(b[3]) and _path_site(b[1],b[2]) else {str:'str',bytes:'bytes_hex',int:'int',float:'float',bool:'bool',type(None):'none'}[type(b[3])],
             'target_sha256':sha256(source.encode()).hexdigest()} for b in chosen]


def canonical_edit(edit):
    if not isinstance(edit,dict) or set(edit)!={'binding','literal_type','value'} or any(not isinstance(x,str) for x in edit.values()):
        raise ValueError('control edit fields')
    result=dict(edit)
    if result['literal_type']=='path_component':
        if not _component(result['value']):raise ValueError('path component must be one filename without traversal')
        return result
    if result['literal_type']=='pytest_ini':
        from .ini_control import ini_values
        ini_values(result['value']);return result
    if result['literal_type']=='bool' and result['value'] in {'True','False'}:
        result['value']=result['value'].lower()
    if result['literal_type']=='none' and result['value']=='None':result['value']='null'
    _value(result['literal_type'],result['value'])
    return result


def construct_control(proposal):
    if not isinstance(proposal,dict) or set(proposal)!={'target_test','control_edit','intended_delta','expected_buggy_behavior'}:
        raise ValueError('control proposal fields')
    source=proposal['target_test'];edit=canonical_edit(proposal['control_edit'])
    menu=catalog(source)
    if edit['binding'] not in {x['binding'] for x in menu}:raise ValueError('control selector is not in the source-bound menu')
    if edit['literal_type']=='pytest_ini':
        from .ini_control import construct_ini_pair,normalized_ini_pair
        canonical={**proposal,'control_edit':edit}
        pair,codes=construct_ini_pair(canonical)
        if codes:raise ValueError('control INI construction rejected: '+', '.join(codes))
        checked=validate_pair_v20(parse_candidate_object(normalized_ini_pair(pair,canonical)))
        if not checked.valid:raise ValueError('control INI contrast rejected')
        return pair,edit,{'target_literal':next(x['literal_repr'] for x in menu if x['binding']==edit['binding']),
                          'control_literal':repr(edit['value'])[:256]}
    entries=_sites(source) if edit['binding'].startswith('@literal:') else _bindings(source)
    matches=[b for b in entries if b[0]==edit['binding']]
    if len(matches)!=1:raise ValueError('control selector is not unique')
    selected=matches[0]
    _,inner,node,old,containers=selected
    replacement=edit['value'] if edit['literal_type']=='path_component' else _value(edit['literal_type'],edit['value'])
    if type(old) is type(replacement) and old==replacement:raise ValueError('control edit makes no change')
    if _program(replacement) is not None:raise ValueError('control replacement cannot be a Python program')
    control=_splice(inner,node,replacement)
    for parent,container,kind in reversed(containers):
        control=_splice(parent,container,control.encode('utf-8') if kind is bytes else control)
    pair={'target_test':source,'control_test':control,'intended_delta':proposal['intended_delta'],
          'expected_buggy_behavior':proposal['expected_buggy_behavior']}
    candidate=parse_candidate_object(pair)
    if len(control)>20000:raise ValueError('control result bounds')
    checked=validate_pair_v20(parse_candidate_object(_normalized_path_pair(pair,selected,replacement))) if edit['literal_type']=='path_component' else validate_pair_v20(candidate)
    findings=[f.code for f in checked.findings if f.severity=='error']
    if not edit['binding'].startswith('@literal:'):
        from .binding_use import binding_use_codes
        findings+=list(binding_use_codes(pair,{**proposal,'control_edit':edit}))
    for member in (source,control):
        findings += [f.code for f in validate_target_v29(TargetCandidate(member,candidate.expected_target_behavior)).findings if f.severity=='error']
    if findings:raise ValueError('control contrast rejected: '+', '.join(sorted(set(findings))))
    return pair,edit,{'target_literal':repr(old)[:256],'control_literal':repr(replacement)[:256],
                      'literal_display_truncated':len(repr(old))>256 or len(repr(replacement))>256}


def repair_schema(source,*,path_inputs=False):
    choices=[x['binding'] for x in catalog(source,path_inputs=path_inputs)]
    if not choices:raise ValueError('target has no supported data intervention')
    return {'type':'object','additionalProperties':False,'required':['decision','control_edit','intended_delta','expected_buggy_behavior'],
        'properties':{'decision':{'type':'string','enum':['propose_control','no_supported_control','target_refactor_required']},
            'control_edit':{'type':['object','null'],'additionalProperties':False,'required':['binding','literal_type','value'],
            'properties':{'binding':{'type':'string','enum':choices},'literal_type':{'type':'string','enum':['str','bytes_hex','int','float','bool','none','pytest_ini']+(['path_component'] if path_inputs else [])},'value':{'type':'string'}}},
            'intended_delta':{'type':'string'},'expected_buggy_behavior':{'type':'object','additionalProperties':False,
                'required':['target','control'],'properties':{'target':{'type':'string'},'control':{'type':'string'}}}}}
