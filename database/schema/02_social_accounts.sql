-- Generated from database/models by `python -m database.models.schema_sql`. Don't edit by hand.

-- webhook_events: Notifications received from platforms

CREATE TABLE webhook_events (
	id BIGSERIAL NOT NULL, 
	provider VARCHAR(64) NOT NULL, 
	payload JSONB NOT NULL, 
	received_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	CONSTRAINT pk_webhook_events PRIMARY KEY (id)
);

CREATE INDEX ix_webhook_events_provider ON webhook_events (provider);

-- connected_accounts: A workspace's login or keys for one integration (encrypted by the backend)

CREATE TABLE connected_accounts (
	workspace_id VARCHAR(40) NOT NULL, 
	integration VARCHAR(64) NOT NULL, 
	secret TEXT NOT NULL, 
	account_name VARCHAR(200), 
	connected_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	CONSTRAINT pk_connected_accounts PRIMARY KEY (workspace_id, integration), 
	CONSTRAINT fk_connected_accounts_workspace_id_workspaces FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE
);

-- oauth_states: Links a platform login redirect back to the workspace (short-lived)

CREATE TABLE oauth_states (
	state VARCHAR(64) NOT NULL, 
	workspace_id VARCHAR(40) NOT NULL, 
	integration VARCHAR(64) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	CONSTRAINT pk_oauth_states PRIMARY KEY (state), 
	CONSTRAINT fk_oauth_states_workspace_id_workspaces FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE
);
