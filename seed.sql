INSERT INTO categories (name) VALUES
  ('Workshop'),
  ('Fundraiser'),
  ('Social'),
  ('Cleanup');

INSERT INTO venues (name, address) VALUES
  ('Riverside Community Center', '100 Main St'),
  ('Oak Park Pavilion', '45 Oak Ave'),
  ('Downtown Plaza Stage', '200 Center Blvd');

INSERT INTO volunteers (name, email) VALUES
  ('Alex Rivera', 'alex@example.org'),
  ('Jordan Lee', 'jordan@example.org'),
  ('Sam Patel', 'sam@example.org'),
  ('Taylor Kim', 'taylor@example.org');

INSERT INTO events (title, event_date, duration_minutes, description, venue_id, category_id) VALUES
  ('Spring planting workshop', '2026-04-05', 120, 'Learn native plants', 1, 1),
  ('Park cleanup day', '2026-04-12', 180, 'Volunteer morning', 2, 4),
  ('Music in the plaza', '2026-04-20', 90, 'Local bands', 3, 3);

INSERT INTO event_organizers (event_id, volunteer_id) VALUES
  (1, 1), (1, 2),
  (2, 3),
  (3, 1), (3, 4);
