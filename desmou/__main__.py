"""Offline application entry point."""
import argparse

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(description='DesMou — Open Engineering Workspace')
    parser.add_argument('--version', action='version', version=__version__)
    parser.add_argument('--lang', choices=('en', 'el'), default='en')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--status', action='store_true')
    modes.add_argument('--browser', action='store_true', help='explicit system browser fallback')
    modes.add_argument('--smoke-browser', action='store_true', help='launch, await authenticated UI, close')
    args = parser.parse_args(argv)
    if args.status:
        message = {'en': 'Application foundation (T002)', 'el': 'Βάση εφαρμογής (T002)'}[args.lang]
        print(f'DesMou {__version__}: {message}')
        return 0
    from .api.launcher import launch
    return launch(args.browser, args.lang, args.smoke_browser)


if __name__ == '__main__':
    raise SystemExit(main())
