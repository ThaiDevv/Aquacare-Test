-- V2__seed_provisioned_mac_projection.sql
-- Task: OOP-28 [S2-06] | Service: svc-pond-config | Schema: pond_config_schema
-- Temporary pre-seeded MAC catalog for Sprint 2 (replaced by DeviceProvisioned consumer in Sprint 5).
-- Includes the two OOP-6 dev simulator MACs (A1:B2:C3:D4:E5:F6, B1:B2:C3:D4:E5:F6) and extra sample MACs
-- for multi-pond and concurrency testing. owner_user_id is NULL so any CUSTOMER account can bind during dev.

INSERT INTO pond_config_schema.provisioned_mac_projection (
    device_mac,
    owner_user_id,
    lifecycle_status
)
VALUES
    ('A1:B2:C3:D4:E5:F6', NULL, 'INSTALLED'),
    ('B1:B2:C3:D4:E5:F6', NULL, 'INSTALLED'),
    ('C1:B2:C3:D4:E5:F6', NULL, 'INSTALLED'),
    ('D1:B2:C3:D4:E5:F6', NULL, 'INSTALLED'),
    ('AA:BB:CC:DD:EE:01', NULL, 'INSTALLED'),
    ('AA:BB:CC:DD:EE:02', NULL, 'INSTALLED'),
    ('AA:BB:CC:DD:EE:03', NULL, 'INSTALLED'),
    ('AA:BB:CC:DD:EE:04', NULL, 'INSTALLED'),
    ('10:20:30:40:50:01', NULL, 'INSTALLED'),
    ('10:20:30:40:50:02', NULL, 'INSTALLED')
ON CONFLICT (device_mac) DO NOTHING;
