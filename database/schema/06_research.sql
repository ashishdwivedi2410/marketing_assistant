-- Generated from database/models by `python -m database.models.schema_sql`. Don't edit by hand.

-- research_snapshots: Trends, keywords and competitor findings from each pipeline run

CREATE TABLE research_snapshots (
	id BIGSERIAL NOT NULL, 
	workspace_id VARCHAR(40) NOT NULL, 
	job_id VARCHAR(40), 
	kind VARCHAR(64) NOT NULL, 
	data JSONB NOT NULL, 
	taken_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	CONSTRAINT pk_research_snapshots PRIMARY KEY (id), 
	CONSTRAINT fk_research_snapshots_workspace_id_workspaces FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE, 
	CONSTRAINT fk_research_snapshots_job_id_jobs FOREIGN KEY(job_id) REFERENCES jobs (id) ON DELETE SET NULL
);

CREATE INDEX ix_research_workspace_kind_taken ON research_snapshots (workspace_id, kind, taken_at);
