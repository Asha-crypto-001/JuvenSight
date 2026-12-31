#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""

import os
import sys


def main():
    # Tell Django which settings module to use before running commands such
    # as runserver, migrate, test, or check.
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "juvensight.settings")

    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
