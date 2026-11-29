#!/usr/bin/env python3
"""Check local MCP prerequisites; connect only when explicitly invoked with --connect."""
import argparse
import json
import shutil
import subprocess
import sys

URL='https://ai.metricool.com/mcp'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--connect',action='store_true',help='Add the official MCP and start user-owned browser authentication')
    args=p.parse_args();codex=shutil.which('codex')
    if not codex:
        print(json.dumps({'codex_cli':False,'next':'Use the Metricool connection available in your Codex app, or install the official Codex CLI.'}));return 1
    existing=subprocess.run([codex,'mcp','get','metricool','--json'],capture_output=True,text=True)
    configured=existing.returncode==0
    if not args.connect:
        # Do not print server config: it may contain private headers or credentials.
        print(json.dumps({'codex_cli':True,'metricool_configured':configured,
                          'authentication':'not_verified','endpoint':URL}));return 0
    if configured:
        data=json.loads(existing.stdout)
        transport=data.get('transport',{})
        current=transport.get('url') if isinstance(transport,dict) else None
        if current!=URL:raise ValueError('Existing metricool configuration differs; inspect it without overwriting it')
    else:
        subprocess.run([codex,'mcp','add','metricool','--url',URL],check=True)
    subprocess.run([codex,'mcp','login','metricool'],check=True)
    print('Authentication command completed. In Codex, verify by reading brands; no post has been created.')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,OSError,subprocess.CalledProcessError) as e:
        print(f'Setup incomplete: {e}',file=sys.stderr);sys.exit(2)
