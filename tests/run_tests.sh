#!/bin/sh
mkdir -p /reports
pytest -v --junitxml=/reports/report.xml test_app.py
rc=$?
chmod -R a+rwX /reports
exit $rc
