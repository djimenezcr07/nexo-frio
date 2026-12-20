PRAGMA foreign_keys = ON;
CREATE TABLE lots (
 lot INTEGER PRIMARY KEY,
 day TEXT NOT NULL,
 hub TEXT NOT NULL CHECK(hub IN ('Heredia','Cartago','Alajuela')),
 commodity TEXT NOT NULL CHECK(commodity IN ('berries','greens','stonefruit')),
 target_c REAL NOT NULL,
 travel_min INTEGER NOT NULL CHECK(travel_min >= 60),
 delay_min INTEGER NOT NULL CHECK(delay_min >= 0),
 damaged INTEGER NOT NULL CHECK(damaged IN (0,1)),
 value_crc INTEGER NOT NULL CHECK(value_crc > 0)
);
CREATE TABLE telemetry (
 lot INTEGER NOT NULL REFERENCES lots,
 offset_min INTEGER NOT NULL CHECK(offset_min BETWEEN -60 AND -5 AND offset_min % 5 = 0),
 temp_c REAL NOT NULL,
 PRIMARY KEY(lot,offset_min)
) WITHOUT ROWID;
CREATE TABLE outcomes (
 lot INTEGER PRIMARY KEY REFERENCES lots,
 label_day TEXT NOT NULL,
 rejected INTEGER NOT NULL CHECK(rejected IN (0,1))
);
