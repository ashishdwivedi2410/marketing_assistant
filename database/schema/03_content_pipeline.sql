-- Generated from database/models by `python -m database.models.schema_sql`. Don't edit by hand.

-- jobs: A post in the pipeline: its status, history, and the agents' shared state

CREATE TABLE jobs (
	id VARCHAR(40) NOT NULL, 
	workspace_id VARCHAR(40) NOT NULL, 
	created_by VARCHAR(40), 
	topic TEXT, 
	platforms JSONB NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	state JSONB NOT NULL, 
	history JSONB NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	CONSTRAINT pk_jobs PRIMARY KEY (id), 
	CONSTRAINT fk_jobs_workspace_id_workspaces FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE, 
	CONSTRAINT fk_jobs_created_by_users FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_jobs_workspace_status_created ON jobs (workspace_id, status, created_at);
