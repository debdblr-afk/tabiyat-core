-- Keep triage routing inside the same closed specialty vocabulary as doctors.
-- Added after the initial v1.1 schema because the app validates it first and the
-- database should refuse an invented specialist too.

ALTER TABLE triage_events
    ADD CONSTRAINT triage_events_specialty_check CHECK (specialty IN (
        'general_physician','gastroenterologist','dermatologist','ent_specialist',
        'ophthalmologist','orthopaedic','neurologist','cardiologist','pulmonologist',
        'endocrinologist','urologist','gynaecologist','paediatrician','psychiatrist',
        'dentist','nephrologist','rheumatologist','general_surgeon','physiotherapist',
        'emergency_department'
    ));
