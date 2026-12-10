"""Simple single-example commands; the existing marksec CLI runs benchmarks."""

import argparse
import json

from .toolkit import Watermarker


def main():
    parser = argparse.ArgumentParser(description='Generate, detect or scrub text with MarkSec.')
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('generate', 'detect', 'scrub'):
        sub = commands.add_parser(name)
        sub.add_argument('--model', required=True, help='Hugging Face model ID or local path')
        sub.add_argument('--method', choices=('KGW', 'Unigram', 'SynthID', 'UW'), default='KGW')
        sub.add_argument('--device', default='auto')
        sub.add_argument('--dtype', default='auto')
        sub.add_argument('--seed', type=int, default=42)
        sub.add_argument('--out', help='Save the full JSON report')
        if name in ('generate', 'scrub'):
            sub.add_argument('--prompt', required=True)
            sub.add_argument('--max-new-tokens', type=int, default=512)
        else:
            sub.add_argument('--prompt', help='Original prompt, required for UW detection')
        if name in ('detect', 'scrub'):
            sub.add_argument('--text', required=True)
        if name == 'scrub':
            sub.add_argument('--attack', choices=('LLMP', 'SIRA', 'SA'), default='LLMP')
    args = parser.parse_args()
    toolkit = Watermarker(model=args.model, method=args.method, device=args.device,
                          dtype=args.dtype, seed=args.seed)
    if args.command == 'generate':
        report = toolkit.generate(args.prompt, max_new_tokens=args.max_new_tokens)
    elif args.command == 'detect':
        report = toolkit.detect(args.text, prompt=args.prompt)
    else:
        report = toolkit.scrub(args.text, prompt=args.prompt, attack=args.attack,
                               max_new_tokens=args.max_new_tokens)
    if args.out:
        report.save(args.out)
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
