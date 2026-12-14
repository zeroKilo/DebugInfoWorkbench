"""Bounded source-declaration parser for name-only parameter evidence."""
import re
from workbench.errors import PdbError

def _fail(code):
    raise PdbError('FRESH_PARAMETER_' + code)

_IDENTIFIER = re.compile(r'[A-Za-z_][A-Za-z0-9_]*\Z')

_KEYWORDS = frozenset('alignas alignof auto bool break case char class const constexpr consteval constinit continue decltype default delete do double else enum explicit extern false float for friend goto if inline int long mutable namespace new noexcept nullptr operator private protected public register reinterpret_cast requires return short signed sizeof static static_assert static_cast struct switch template this thread_local throw true try typedef typename union unsigned using virtual void volatile wchar_t while'.split())

def _parts(declaration, function_name, *, variadic=False):
    """Accept a deliberately narrow, unambiguous C++ declaration grammar.

    More complex declarations (e.g. nested callbacks, macros) must be held,
    not misinterpreted as source parameters. Defaults are stripped only at
    top level. The result is the exact declared argument-name sequence.
    """
    short=function_name.split('::')[-1]
    if not _IDENTIFIER.fullmatch(short):_fail('SOURCE_DECLARATION_UNSUPPORTED')
    if type(declaration) is not str or len(declaration)>8192:
        _fail('SOURCE_DECLARATION_UNSUPPORTED')
    occurrences=list(re.finditer(r'(?<![A-Za-z0-9_])'+re.escape(short)+r'\s*\(',declaration))
    if len(occurrences)!=1:_fail('SOURCE_DECLARATION_FUNCTION_MISMATCH')
    start=occurrences[0].end();depth=1;angle=0;square=0;end=None;args=[];last=start
    for i in range(start,len(declaration)):
        ch=declaration[i]
        if ch in ('"',"'",'\\'):_fail('SOURCE_DECLARATION_UNSUPPORTED')
        if ch=='(':
            # Function-pointer or nested expression args require a real parser.
            _fail('SOURCE_DECLARATION_UNSUPPORTED')
        if ch==')':
            if angle or square:_fail('SOURCE_DECLARATION_UNSUPPORTED')
            depth-=1
            if depth==0:
                if declaration[last:i].strip():args.append(declaration[last:i].strip())
                elif args and variadic:_fail('SOURCE_DECLARATION_UNSUPPORTED')
                end=i
                break
        if ch=='<':angle+=1
        if ch=='>':
            angle-=1
            if angle<0:_fail('SOURCE_DECLARATION_UNSUPPORTED')
        if ch=='[':square+=1
        if ch==']':
            square-=1
            if square<0:_fail('SOURCE_DECLARATION_UNSUPPORTED')
        if ch==',' and not angle and not square:
            part=declaration[last:i].strip()
            if not part:_fail('SOURCE_DECLARATION_UNSUPPORTED')
            args.append(part);last=i+1
    if end is None:_fail('SOURCE_DECLARATION_UNSUPPORTED')
    if variadic:
        if len(args)<2 or args[-1]!='...':_fail('SOURCE_VARIADIC_MARKER_MISMATCH')
        args.pop()
    results=[]
    for raw in args:
        if raw=='...':_fail('SOURCE_VARIADIC_UNSUPPORTED')
        core=raw.split('=',1)[0].strip()
        if not core or '...' in core or '(' in core or ')' in core:
            _fail('SOURCE_DECLARATION_UNSUPPORTED')
        match=re.search(r'([A-Za-z_][A-Za-z0-9_]*)\s*$',core)
        if match is None:_fail('SOURCE_UNNAMED_ARGUMENT')
        prefix=core[:match.start()].strip()
        if not prefix or match.group(1) in _KEYWORDS:
            _fail('SOURCE_UNNAMED_ARGUMENT')
        results.append(match.group(1))
    return results
