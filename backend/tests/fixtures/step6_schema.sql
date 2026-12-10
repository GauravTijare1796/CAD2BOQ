-- Frozen from Step 6 commit 8abc176; independent of current model metadata.

CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(64) NOT NULL, 
	password_hash TEXT NOT NULL, 
	is_demo BOOLEAN NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id)
);

CREATE TABLE drawings (
	id INTEGER NOT NULL, 
	owner_id INTEGER, 
	is_demo_sample BOOLEAN DEFAULT '0' NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	filename VARCHAR(255) NOT NULL, 
	filepath VARCHAR(512) NOT NULL, 
	status VARCHAR(50), 
	file_size INTEGER, 
	unit VARCHAR(20), 
	unit_confident BOOLEAN, 
	unit_override VARCHAR(20), 
	viewer_preferences_json TEXT, 
	total_elements INTEGER, 
	verified_elements INTEGER, 
	boq_stale BOOLEAN DEFAULT '1' NOT NULL, 
	created_at DATETIME, 
	updated_at DATETIME, 
	error_message TEXT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES users (id)
);

CREATE TABLE audit_logs (
	id INTEGER NOT NULL, 
	drawing_id INTEGER, 
	element_id INTEGER, 
	action VARCHAR(100) NOT NULL, 
	details_json TEXT, 
	user VARCHAR(100), 
	timestamp DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(drawing_id) REFERENCES drawings (id) ON DELETE CASCADE
);

CREATE TABLE boq_items (
	id INTEGER NOT NULL, 
	drawing_id INTEGER NOT NULL, 
	sr_no INTEGER NOT NULL, 
	description VARCHAR(512) NOT NULL, 
	unit VARCHAR(20) NOT NULL, 
	quantity FLOAT NOT NULL, 
	element_type VARCHAR(50) NOT NULL, 
	formula VARCHAR(255), 
	source_element_ids TEXT, 
	rate FLOAT, 
	amount FLOAT, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(drawing_id) REFERENCES drawings (id) ON DELETE CASCADE
);

CREATE TABLE elements (
	id INTEGER NOT NULL, 
	element_id VARCHAR(50) NOT NULL, 
	drawing_id INTEGER NOT NULL, 
	type VARCHAR(50) NOT NULL, 
	source_entity_id VARCHAR(100), 
	source_entity_type VARCHAR(50), 
	layer VARCHAR(255), 
	detection_method VARCHAR(50), 
	confidence FLOAT, 
	geometry_json TEXT, 
	properties_json TEXT, 
	measurements_json TEXT, 
	verification_status VARCHAR(50), 
	verified_by VARCHAR(100), 
	verified_at DATETIME, 
	rejection_reason TEXT, 
	created_at DATETIME, 
	updated_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(drawing_id) REFERENCES drawings (id) ON DELETE CASCADE
);

CREATE TABLE quantity_calculations (
	id INTEGER NOT NULL, 
	element_id INTEGER NOT NULL, 
	formula VARCHAR(255) NOT NULL, 
	formula_expression VARCHAR(255) NOT NULL, 
	inputs_json TEXT NOT NULL, 
	quantity FLOAT NOT NULL, 
	unit VARCHAR(20) NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (element_id), 
	FOREIGN KEY(element_id) REFERENCES elements (id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX ix_users_username ON users (username);

CREATE INDEX ix_drawings_id ON drawings (id);

CREATE INDEX ix_drawings_owner_id ON drawings (owner_id);

CREATE INDEX ix_audit_logs_id ON audit_logs (id);

CREATE INDEX ix_boq_items_id ON boq_items (id);

CREATE INDEX ix_elements_id ON elements (id);

CREATE INDEX ix_quantity_calculations_id ON quantity_calculations (id);
