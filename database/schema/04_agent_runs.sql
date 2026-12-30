-- Generated from database/models by `python -m database.models.schema_sql`. Don't edit by hand.

-- agent_runs: Every time an agent ran: how long, and whether it worked

CREATE TABLE agent_runs (
	id BIGSERIAL NOT NULL, 
	job_id VARCHAR(40) NOT NULL, 
	agent VARCHAR(64) NOT NULL, 
	ok BOOLEAN NOT NULL, 
	seconds FLOAT, 
	error TEXT, 
	note TEXT, 
	started_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	CONSTRAINT pk_agent_runs PRIMARY KEY (id), 
	CONSTRAINT fk_agent_runs_job_id_jobs FOREIGN KEY(job_id) REFERENCES jobs (id) ON DELETE CASCADE
);

CREATE INDEX ix_agent_runs_agent ON agent_runs (agent);

CREATE INDEX ix_agent_runs_job_id ON agent_runs (job_id);
