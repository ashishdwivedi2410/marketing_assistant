-- Generated from database/models by `python -m database.models.schema_sql`. Don't edit by hand.

-- agent_settings: A workspace's model choice for one agent (Settings page); overrides connect.py

CREATE TABLE agent_settings (
	workspace_id VARCHAR(40) NOT NULL, 
	agent VARCHAR(64) NOT NULL, 
	provider VARCHAR(32), 
	fallback VARCHAR(32), 
	model VARCHAR(200), 
	temperature FLOAT, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	CONSTRAINT pk_agent_settings PRIMARY KEY (workspace_id, agent), 
	CONSTRAINT fk_agent_settings_workspace_id_workspaces FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE
);
