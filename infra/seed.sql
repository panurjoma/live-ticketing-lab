INSERT INTO concerts (id, name) VALUES ('rosalia-2026', 'Rosalía live') ON CONFLICT DO NOTHING;
INSERT INTO inventory (concert_id, capacity) VALUES ('rosalia-2026', 300) ON CONFLICT DO NOTHING;
