-- Generated from database/models by `python -m database.models.schema_sql`. Don't edit by hand.

-- llm_usage: One AI model call (success or failure): agent, provider, model, tokens, cost

CREATE TABLE llm_usage (
	id BIGSERIAL NOT NULL, 
	workspace_id VARCHAR(40), 
	agent VARCHAR(64) NOT NULL, 
	kind VARCHAR(16) NOT NULL, 
	provider VARCHAR(32) NOT NULL, 
	model VARCHAR(200) NOT NULL, 
	input_tokens INTEGER NOT NULL, 
	output_tokens INTEGER NOT NULL, 
	units JSONB NOT NULL, 
	cost_usd NUMERIC(12, 6), 
	ok BOOLEAN NOT NULL, 
	error TEXT, 
	latency_ms INTEGER, 
	at TIMESTAMP WITH TIME ZONE NOT NULL, 
	CONSTRAINT pk_llm_usage PRIMARY KEY (id), 
	CONSTRAINT fk_llm_usage_workspace_id_workspaces FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE
);

CREATE INDEX ix_llm_usage_workspace_at ON llm_usage (workspace_id, at);
