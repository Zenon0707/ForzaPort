"""Enable only required routing options, preserving unrelated INI text/settings."""
import configparser
import re


def enable_overrides(data):
    text=data.decode('utf-8-sig');parser=configparser.ConfigParser(inline_comment_prefixes=(';','#'));parser.read_string(text)
    newline='\r\n' if '\r\n' in text else '\n'
    lines=text.splitlines(keepends=True)
    for section,key in [('Global','Enabled'),('Files','EnableMediaOverrides')]:
        start=next((i for i,line in enumerate(lines) if re.fullmatch(r'\s*\['+re.escape(section)+r'\]\s*(?:[;#].*)?(?:\r?\n)?',line,re.I)),None)
        if start is None:
            if lines and not lines[-1].endswith(('\n','\r')):lines[-1]+=newline
            lines.extend(['['+section+']'+newline,key+'=1'+newline]);continue
        end=next((i for i in range(start+1,len(lines)) if re.match(r'\s*\[',lines[i])),len(lines))
        matches=[i for i in range(start+1,end) if re.match(r'\s*'+re.escape(key)+r'\s*=',lines[i],re.I)]
        if len(matches)>1:raise ValueError('Ambiguous runtime INI option')
        if matches:
            i=matches[0]
            lines[i]=re.sub(r'^(\s*'+re.escape(key)+r'\s*=\s*)([^;#\r\n]*)',
                            lambda m:m[1]+'1'+re.search(r'\s*$',m[2])[0],lines[i],flags=re.I)
        else:
            if end and not lines[end-1].endswith(('\n','\r')):lines[end-1]+=newline
            lines.insert(end,key+'=1'+newline)
    result=''.join(lines).encode('utf-8')
    if data.startswith(b'\xef\xbb\xbf'):result=b'\xef\xbb\xbf'+result
    check=configparser.ConfigParser(inline_comment_prefixes=(';','#'));check.read_string(result.decode('utf-8-sig'))
    if not check.getboolean('Global','Enabled') or not check.getboolean('Files','EnableMediaOverrides'):
        raise ValueError('Runtime configuration validation failed')
    return result
