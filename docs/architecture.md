# Architecture

## Goals

- shared backend for customer, driver, fleet, admin and business client apps
- secure access via Supabase Auth + Django API layer
- explicit validation and audit for high-risk business operations
- separation between database integrity and application orchestration

## Layout

The project follows a modular Django app structure organized by domain. This allows separate concerns without inventing duplicate business rules in the client apps.

## Security principles

- no privileged database credentials in frontend clients
- trusted backend for status-changing operations
- use RLS as a database boundary, not as a standalone app security model
- validate token claims and profile mapping before authorizing access

## Current maturity

This repository is in the foundation phase. It includes the required project skeleton and documentation, but not the full domain implementation or production-grade payment integration.
