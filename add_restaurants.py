from database import get_db_connection

c = get_db_connection()

c.execute("""
INSERT OR IGNORE INTO restaurants
(id, name, address, latitude, longitude, total_tables, average_stay_minutes)
VALUES
(2, 'Spice Bistro', 'Bhilai, Chhattisgarh', 21.1900, 81.3500, 12, 35)
""")

c.execute("""
INSERT OR IGNORE INTO restaurants
(id, name, address, latitude, longitude, total_tables, average_stay_minutes)
VALUES
(3, 'The Grand Diner', 'Bhilai, Chhattisgarh', 21.1950, 81.3550, 20, 40)
""")

c.commit()
c.close()

print("Restaurants added successfully!")