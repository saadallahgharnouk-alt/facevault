"""Bind the portable skill modules without changing the host import path."""

from importlib import import_module

attendance = import_module("skills.facevault-attendance.scripts.attendance")
policies = import_module("skills.facevault-attendance.scripts.policies")
