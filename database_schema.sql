-- ============================================================================
-- database_schema.sql - Schema do banco de dados MVP
-- Executar: psql -U var_user -d var_dss_db -f database_schema.sql
-- ============================================================================

-- Tabela de vídeos carregados
CREATE TABLE IF NOT EXISTS videos (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL UNIQUE,
    filepath VARCHAR(512) NOT NULL,
    file_size_mb INT,
    duration_seconds INT,
    fps DECIMAL(5,2),
    width INT,
    height INT,
    total_frames INT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) DEFAULT 'uploaded', -- uploaded, processing, completed, failed
    processing_error TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de datasets de treinamento
CREATE TABLE IF NOT EXISTS training_datasets (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    video_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de relacionamento vídeo-dataset
CREATE TABLE IF NOT EXISTS dataset_videos (
    id SERIAL PRIMARY KEY,
    dataset_id INT NOT NULL REFERENCES training_datasets(id) ON DELETE CASCADE,
    video_id INT NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    label INT NOT NULL, -- 0=Normal, 1=Falta, 2=Pênalti
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de predições
CREATE TABLE IF NOT EXISTS predictions (
    id SERIAL PRIMARY KEY,
    video_id INT NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    event_type VARCHAR(50), -- Normal, Falta, Pênalti
    confidence DECIMAL(5,4),
    probability_normal DECIMAL(5,4),
    probability_falta DECIMAL(5,4),
    probability_penalti DECIMAL(5,4),
    features_extracted BOOLEAN DEFAULT false,
    frames_analyzed INT DEFAULT 0,
    processing_time_seconds DECIMAL(10,2),
    model_version VARCHAR(100),
    predicted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de modelos treinados
CREATE TABLE IF NOT EXISTS models (
    id SERIAL PRIMARY KEY,
    version VARCHAR(100) NOT NULL UNIQUE,
    model_type VARCHAR(50), -- random_forest, cnn, etc
    accuracy DECIMAL(5,4),
    precision DECIMAL(5,4),
    recall DECIMAL(5,4),
    f1_score DECIMAL(5,4),
    training_samples INT,
    validation_samples INT,
    training_time_seconds DECIMAL(10,2),
    hyperparameters JSON,
    is_active BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de features extraídas
CREATE TABLE IF NOT EXISTS video_features (
    id SERIAL PRIMARY KEY,
    video_id INT NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    feature_type VARCHAR(100), -- optical_flow, color_histogram, edges, etc
    feature_data BYTEA, -- Dados binários das features
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de logs
CREATE TABLE IF NOT EXISTS logs (
    id SERIAL PRIMARY KEY,
    level VARCHAR(20), -- INFO, WARNING, ERROR
    message TEXT,
    component VARCHAR(100),
    video_id INT REFERENCES videos(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Índices para performance
CREATE INDEX IF NOT EXISTS idx_videos_status ON videos (status);
CREATE INDEX IF NOT EXISTS idx_videos_uploaded_at ON videos (uploaded_at);
CREATE INDEX IF NOT EXISTS idx_predictions_video_id ON predictions(video_id);
CREATE INDEX IF NOT EXISTS idx_predictions_event_type ON predictions(event_type);
CREATE INDEX IF NOT EXISTS idx_dataset_videos_dataset_id ON dataset_videos(dataset_id);
CREATE INDEX IF NOT EXISTS idx_dataset_videos_label ON dataset_videos(label);
CREATE INDEX IF NOT EXISTS idx_models_version ON models(version);
CREATE INDEX IF NOT EXISTS idx_models_is_active ON models(is_active);
CREATE INDEX IF NOT EXISTS idx_logs_level ON logs(level);
CREATE INDEX IF NOT EXISTS idx_logs_created_at ON logs(created_at);

-- ============================================================================
-- Inserir modelo padrão (baseline)
-- ============================================================================
INSERT INTO models (version, model_type, accuracy, precision, recall, f1_score, training_samples, validation_samples, is_active)
VALUES (
    '1.0.0-baseline',
    'random_forest',
    0.80,
    0.79,
    0.78,
    0.78,
    0,
    0,
    true
) ON CONFLICT (version) DO NOTHING;

-- ============================================================================
-- Procedures úteis
-- ============================================================================

-- Procedure: Obter estatísticas do banco
CREATE OR REPLACE FUNCTION get_database_stats()
RETURNS TABLE (
    total_videos BIGINT,
    processed_videos BIGINT,
    pending_videos BIGINT,
    total_predictions BIGINT,
    average_confidence DECIMAL,
    model_count BIGINT,
    active_model VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        (SELECT COUNT(*) FROM videos)::BIGINT,
        (SELECT COUNT(*) FROM videos WHERE status = 'completed')::BIGINT,
        (SELECT COUNT(*) FROM videos WHERE status IN ('uploaded', 'processing'))::BIGINT,
        (SELECT COUNT(*) FROM predictions)::BIGINT,
        (SELECT AVG(confidence) FROM predictions)::DECIMAL,
        (SELECT COUNT(*) FROM models)::BIGINT,
        (SELECT version FROM models WHERE is_active = true LIMIT 1)::VARCHAR;
END;
$$ LANGUAGE plpgsql;

-- Procedure: Obter vídeos pendentes
CREATE OR REPLACE FUNCTION get_pending_videos(limit_rows INT DEFAULT 10)
RETURNS TABLE (
    id INT,
    filename VARCHAR,
    uploaded_at TIMESTAMP,
    file_size_mb INT
) AS $$
BEGIN
    RETURN QUERY
    SELECT v.id, v.filename, v.uploaded_at, v.file_size_mb
    FROM videos v
    WHERE v.status IN ('uploaded', 'processing')
    ORDER BY v.uploaded_at ASC
    LIMIT limit_rows;
END;
$$ LANGUAGE plpgsql;