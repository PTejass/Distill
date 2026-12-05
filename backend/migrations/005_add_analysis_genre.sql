-- 005_add_analysis_genre.sql
-- Run this in Supabase -> SQL Editor

ALTER TABLE public.analyses
ADD COLUMN IF NOT EXISTS genre VARCHAR(32);

CREATE OR REPLACE FUNCTION public.create_submission_with_analysis(
    p_user_id UUID,
    p_content_hash VARCHAR(64),
    p_items JSONB,
    p_analysis_text TEXT,
    p_word_count INTEGER,
    p_model_used VARCHAR(100),
    p_title VARCHAR(120) DEFAULT NULL,
    p_genre VARCHAR(32) DEFAULT 'general'
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_sub_id UUID := gen_random_uuid();
    v_sub_created_at TIMESTAMPTZ;
    v_ana_id UUID := gen_random_uuid();
    v_ana_created_at TIMESTAMPTZ;
    v_items_out JSONB;
BEGIN
    INSERT INTO public.submissions (id, user_id, content_hash)
    VALUES (v_sub_id, p_user_id, p_content_hash)
    RETURNING created_at INTO v_sub_created_at;

    INSERT INTO public.submission_items (id, submission_id, position, content, word_count)
    SELECT
        gen_random_uuid(),
        v_sub_id,
        (item->>'position')::INTEGER,
        item->>'content',
        (item->>'word_count')::INTEGER
    FROM jsonb_array_elements(p_items) AS item;

    INSERT INTO public.analyses (id, submission_id, title, genre, analysis_text, word_count, model_used)
    VALUES (v_ana_id, v_sub_id, p_title, p_genre, p_analysis_text, p_word_count, p_model_used)
    RETURNING created_at INTO v_ana_created_at;

    SELECT jsonb_agg(
        jsonb_build_object(
            'position', si.position,
            'content', si.content,
            'word_count', si.word_count
        )
        ORDER BY si.position
    )
    INTO v_items_out
    FROM public.submission_items si
    WHERE si.submission_id = v_sub_id;

    RETURN jsonb_build_object(
        'id', v_sub_id,
        'created_at', v_sub_created_at,
        'analysis', jsonb_build_object(
            'id', v_ana_id,
            'title', p_title,
            'genre', p_genre,
            'analysis_text', p_analysis_text,
            'word_count', p_word_count,
            'model_used', p_model_used,
            'created_at', v_ana_created_at
        ),
        'items', COALESCE(v_items_out, '[]'::jsonb)
    );
END;
$$;
