PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;
CREATE TABLE transactions (
	id INTEGER NOT NULL, 
	amount FLOAT NOT NULL, 
	type VARCHAR NOT NULL, 
	category VARCHAR NOT NULL, 
	description VARCHAR NOT NULL, 
	date DATE NOT NULL, 
	PRIMARY KEY (id)
);
INSERT INTO transactions VALUES(1,1000.0,'expense','shopping','T-shirt','2026-04-05');
INSERT INTO transactions VALUES(2,2000.0,'income','job','Backend Project gig','2026-04-04');
INSERT INTO transactions VALUES(3,60000.0,'income','job','Salary','2026-04-01');
INSERT INTO transactions VALUES(4,6000.0,'expense','accessory','Bike paddock stand','2026-04-03');
INSERT INTO transactions VALUES(5,50.0,'expense','grocery','Milk','2026-04-06');
INSERT INTO transactions VALUES(7,65000.0,'income','job','Salary','2026-04-06');

CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR NOT NULL, 
	email VARCHAR NOT NULL, 
	password_hash VARCHAR NOT NULL, 
	role VARCHAR NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (username), 
	UNIQUE (email)
);
INSERT INTO users VALUES(1,'rohan','rohan@yahoo.com','$argon2id$v=19$m=65536,t=3,p=4$7L8gEi2mrkOiKi/nCRiL1Q$OvgqfcghTRWw+owaqLFbXFW0fdKfix50jPK54CFBDIQ','admin');
INSERT INTO users VALUES(2,'vinod','vinod@gmail.com','$argon2id$v=19$m=65536,t=3,p=4$yiEufaS8RjE0pOJzNBJXLw$L8ZP1F49pkpOttg3xe+IkdmhAf6S7cjeVhHgLtGS79I','analyst');
INSERT INTO users VALUES(3,'vinay','vinay@gmail.com','$argon2id$v=19$m=65536,t=3,p=4$XzPzJF2XbVrjVKCS7354vQ$yZkoiLXraQsSBUQe1o3bgrqPCFwWamqWS9h1wolGBB8','viewer');
CREATE INDEX ix_transactions_id ON transactions (id);
CREATE INDEX ix_users_id ON users (id);
COMMIT;
