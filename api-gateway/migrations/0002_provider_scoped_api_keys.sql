-- Bind each newly issued SuSu AI key to exactly one provider and model.
-- Existing keys remain NULL-scoped for backward compatibility.
ALTER TABLE api_keys ADD COLUMN provider_id TEXT;
ALTER TABLE api_keys ADD COLUMN model_name TEXT;
