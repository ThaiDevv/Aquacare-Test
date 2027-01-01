-- V5__index_outbox_pending_aggregate.sql
-- Task: OOP-43 [S3-10] | Service: svc-iot-device | Schema: iot_device_schema
-- Partial index matching the head-of-line FIFO NOT EXISTS lookup in
-- DeviceOutboxRepository.lockNextPendingBatch so backlog draining avoids quadratic scans.

CREATE INDEX IF NOT EXISTS idx_iot_outbox_events_pending_aggregate
    ON iot_device_schema.outbox_events (aggregate_type, aggregate_id, sequence_no ASC)
    WHERE status = 'PENDING';
