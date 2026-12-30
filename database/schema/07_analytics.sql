-- Generated from database/models by `python -m database.models.schema_sql`. Don't edit by hand.

-- post_metrics: One metrics reading for one published post

CREATE TABLE post_metrics (
	id BIGSERIAL NOT NULL, 
	workspace_id VARCHAR(40) NOT NULL, 
	job_id VARCHAR(40), 
	platform VARCHAR(32) NOT NULL, 
	post_id VARCHAR(200) NOT NULL, 
	posted_at TIMESTAMP WITH TIME ZONE, 
	metrics JSONB NOT NULL, 
	pulled_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	CONSTRAINT pk_post_metrics PRIMARY KEY (id), 
	CONSTRAINT fk_post_metrics_workspace_id_workspaces FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE, 
	CONSTRAINT fk_post_metrics_job_id_jobs FOREIGN KEY(job_id) REFERENCES jobs (id) ON DELETE SET NULL
);

CREATE INDEX ix_post_metrics_workspace_platform ON post_metrics (workspace_id, platform);
