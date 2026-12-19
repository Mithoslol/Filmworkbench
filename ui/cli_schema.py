"""Read the real argparse parsers of the Filmworkbench scripts and describe them as JSON.

Each script runs as __main__ until it calls parse_args. There the parser is captured and nothing
after it runs, so no command is executed. Run in its own process: python ui/cli_schema.py
"""
import argparse
import contextlib
import io
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The scripts the screen covers, with the group they appear under.
SCRIPTS = {
    'tools/workbench.py': 'Films (workbench)',
    'tools/trial_report.py': 'Trial',
    'tools/trial_voice.py': 'Trial',
    'tools/wb_speech.py': 'Tools',
    'tools/wb_pauses.py': 'Tools',
    'ui/make_image.py': 'Pictures',
    'setup_models.py': 'Setup',
    'doctor.py': 'Recipes (older)',
    'film.py': 'Recipes (older)',
    'render_example.py': 'Recipes (older)',
}


class Captured(BaseException):
    """BaseException, because scripts catch Exception around main() and exit."""

    def __init__(self, parser):
        self.parser = parser


def capture(script):
    """Return the parser that script builds, without running its command."""
    path = ROOT / script
    original = argparse.ArgumentParser.parse_args, argparse.ArgumentParser.parse_known_args

    def stop(self, *args, **kwargs):
        raise Captured(self)

    saved_argv, saved_path = sys.argv[:], sys.path[:]
    sys.argv = [str(path)]
    sys.path[:0] = [str(path.parent), str(ROOT / 'tools'), str(ROOT)]
    argparse.ArgumentParser.parse_args = argparse.ArgumentParser.parse_known_args = stop
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(str(path), run_name='__main__')
    except Captured as found:
        return found.parser
    finally:
        argparse.ArgumentParser.parse_args, argparse.ArgumentParser.parse_known_args = original
        sys.argv, sys.path[:] = saved_argv, saved_path
    raise RuntimeError(f'{script} did not reach parse_args')


def kind(action):
    if isinstance(action, argparse._StoreTrueAction):
        return 'flag'
    if isinstance(action, argparse._AppendAction):
        return 'append'
    if action.nargs in ('+', '*'):
        return 'list'
    if action.type is int:
        return 'int'
    if action.type is float:
        return 'float'
    if action.type is Path or getattr(action.type, '__name__', '') == '<lambda>':
        return 'path'
    return 'text'


def describe(parser):
    """Arguments of one parser in their declared order, plus its subcommands."""
    groups = {}
    for number, group in enumerate(parser._mutually_exclusive_groups):
        for action in group._group_actions:
            groups[action.dest] = number
    args, commands = [], {}
    for action in parser._actions:
        if isinstance(action, argparse._HelpAction):
            continue
        if isinstance(action, argparse._SubParsersAction):
            helps = {choice.dest: choice.help for choice in action._choices_actions}
            for name, sub in action.choices.items():
                commands[name] = dict(help=helps.get(name) or sub.description or '', **describe(sub))
            continue
        default = action.default
        if isinstance(default, Path):
            default = str(default)
        if default is argparse.SUPPRESS:
            default = None
        args.append(dict(
            dest=action.dest,
            flag=max(action.option_strings, key=len) if action.option_strings else None,
            positional=not action.option_strings,
            kind=kind(action),
            choices=[str(c) for c in action.choices] if action.choices else None,
            required=bool(action.required) or (not action.option_strings and action.nargs not in ('?', '*')),
            optional_positional=not action.option_strings and action.nargs in ('?', '*'),
            default=default if isinstance(default, (str, int, float, bool, list, type(None))) else str(default),
            help=action.help or '',
            metavar=action.metavar if isinstance(action.metavar, str) else None,
            group=groups.get(action.dest),
        ))
    return dict(description=parser.description or '', args=args, commands=commands)


def schema():
    out = {}
    for script, group in SCRIPTS.items():
        out[script] = dict(group=group, **describe(capture(script)))
    return out


if __name__ == '__main__':
    json.dump(schema(), sys.stdout, indent=1)
