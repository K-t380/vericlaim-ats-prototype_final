"""Streamlit interface for VeriClaim AI's revised research prototype."""
import hashlib
import json

import streamlit as st

from core import (DEMO, NOTICE_VERSION, PROFILES, MAX_TEXT, ProcessingError,
                  qualification_excerpt, read_document, process_excerpt, redact)

st.set_page_config(page_title='VeriClaim AI | Qualification Processing', page_icon='🎓', layout='wide')
st.title('🎓 VeriClaim AI')
st.subheader('Intelligent Qualification Processing Gateway')
st.caption('Extract • Organise • Prepare for human review')
if DEMO:
    st.info('Public-safe demonstration · fictional CVs only · rule-based examples, not live AI inference.')
else:
    st.warning('Local research mode · only use authorised research documents in a secured environment. This is not a production recruitment system.')

with st.sidebar:
    st.header('Candidate application queue')
    if DEMO:
        profile = st.selectbox('Select fictional candidate', list(PROFILES))
        language, original = PROFILES[profile]
        reference = profile.split(' · ')[0]
    else:
        profile = 'local'
        reference = st.text_input('Pseudonymous application reference', value='LOCAL-001', max_chars=40)
        language = st.selectbox('CV language', ['English','Deutsch','Français'])
    st.markdown('**Processing scope**')
    st.write('Qualifications, awarding institution and completion year.')
    st.caption('No authenticity checks, candidate scoring or automated hiring decisions.')
    if st.button('Clear current session', use_container_width=True):
        for key in list(st.session_state):
            del st.session_state[key]
        st.rerun()

st.markdown('#### 1 · Partial CV processing permission')
st.write('I agree to the partial processing of my CV to extract and organise educational and professional qualifications. Unnecessary personal information is excluded from AI input. AI does not make hiring decisions. I can choose manual processing without disadvantage.')
st.caption(f'Permission notice: {NOTICE_VERSION}. {"Simulated candidate choice." if DEMO else "Research operator records the candidate’s separately obtained permission; the prototype does not authenticate a candidate."}')
choice = st.radio('Candidate choice', ['Not yet recorded', 'Agree to partial processing', 'Choose manual processing'], key='permission_'+profile, horizontal=True)
if choice != 'Agree to partial processing':
    st.session_state.pop('result', None)
    st.session_state.pop('result_key', None)
    st.session_state.pop('parsed', None)
    st.session_state.pop('parsed_key', None)
    for key in list(st.session_state):
        if key.startswith(('excerpt_', 'review_')) or key == 'local_upload':
            del st.session_state[key]
    if choice == 'Choose manual processing':
        st.warning('Manual Processing · no qualification extraction has been run. The application remains eligible for ordinary review.')
    else:
        st.info('Record permission before opening the processing workflow.')
    st.stop()

if not DEMO:
    upload = st.file_uploader('Authorised CV (PDF, DOCX or TXT, up to 5 MB)', type=['pdf','docx','txt'], key='local_upload')
    if not upload:
        st.session_state.pop('result', None)
        st.stop()
    fingerprint = hashlib.sha256(upload.getvalue()).hexdigest()
    if st.session_state.get('parsed_key') != fingerprint:
        st.session_state.pop('parsed', None)
        st.session_state.pop('result', None)
    if st.button('Prepare document text'):
        try:
            st.session_state['parsed'] = read_document(upload.getvalue(), upload.name)
            st.session_state['parsed_key'] = fingerprint
        except Exception:
            st.error('Document could not be read. Check the local Tika service and file format.')
    if 'parsed' not in st.session_state:
        st.stop()
    original = st.session_state['parsed']
else:
    fingerprint = reference

st.markdown('#### 2 · Privacy filter and qualification-only excerpt')
if DEMO:
    with st.expander('Original fictional CV (recruiter view)'):
        st.text(original)
try:
    excerpt = qualification_excerpt(original, language, use_ner=not DEMO)
except Exception:
    st.error('Privacy preparation failed. No model request has been sent. Use manual review or check the local language filter.')
    st.stop()
if not excerpt:
    st.warning('No recognised education heading was found. Review the document manually or enter only its relevant qualification statements below.')
if DEMO:
    st.code(excerpt, language=None)
    approved_excerpt = excerpt
else:
    approved_excerpt = st.text_area('Review and correct the filtered qualification excerpt before AI processing', value=excerpt, height=180, max_chars=MAX_TEXT, key=f'excerpt_{fingerprint}_{language}')
st.caption('Contact details and unrelated sections are excluded where detected. Filtering is not guaranteed anonymisation; review the excerpt before continuing.')
reviewed = st.checkbox('I confirm that the excerpt contains only information necessary for qualification processing.', key=f'review_{profile}_{fingerprint}_{hashlib.sha256(approved_excerpt.encode()).hexdigest()}')
result_key = hashlib.sha256((reference + language + fingerprint + approved_excerpt).encode()).hexdigest()
if st.session_state.get('result_key') != result_key or not reviewed:
    st.session_state.pop('result', None)
if st.button('Extract and organise qualifications', type='primary', disabled=not reviewed or not approved_excerpt.strip()):
    st.session_state.pop('result', None)
    try:
        with st.spinner('Preparing qualification records…'):
            st.session_state['result'] = process_excerpt(approved_excerpt, language, True, reference)
            st.session_state['result_key'] = result_key
    except Exception:
        st.error('Processing failed. Check the local model services or use manual review. No replacement AI result was generated.')

result = st.session_state.get('result')
if not result:
    st.stop()

st.divider()
st.markdown('#### 3 · Qualification processing indicators')
records = result['records']
a,b,c,d = st.columns(4)
a.metric('Extracted records', len(records))
b.metric('Ready for human review', sum(r['status']=='Ready for Human Review' for r in records))
c.metric('Information missing', sum(r['status']=='Information Missing' for r in records))
d.metric('Review required', sum(r['status']=='Review Required' for r in records))
st.caption('Indicators refer only to extraction completeness and clarification needs, not qualification validity.')
if not records:
    st.warning('No qualification record was extracted. Review the original document manually.')

tabs = st.tabs(['Qualification overview','Privacy and permission','Structured JSON','Technology overview'])
with tabs[0]:
    for i, row in enumerate(records, 1):
        with st.container(border=True):
            left,right = st.columns([3,2])
            left.markdown(f'**Qualification {i}**')
            left.text(row['qualification_title'] or 'Not identified')
            if row['status']=='Ready for Human Review':
                right.success(row['status'])
            else:
                right.warning(row['status'])
            st.text('Institution: ' + (row['institution'] or 'Not stated / not identified'))
            st.text('Completion year: ' + (row['completion_year'] or 'Not stated / not identified'))
            st.text('Suggested category: ' + (row['category'] or 'Unclassified'))
            st.caption('Source statement (privacy-filtered CV)')
            st.text(row['source_statement'] or 'No supported source statement')
            for note in row['notes']:
                st.write('• ' + note)
    st.info('Next action: recruiter reviews the original application and determines whether any further checks are necessary.')
with tabs[1]:
    st.write('Processing engine: ' + result['mode'])
    st.json(result['permission'])
    st.caption('Only this filtered excerpt is supplied to the extraction engine. Permission records are session-only in this prototype.')
    st.code(result['processed_excerpt'], language=None)
with tabs[2]:
    export = {'reference':result['reference'],'mode':result['mode'],'permission':result['permission'],'qualifications':records}
    st.json(export)
    st.download_button('Download structured qualification records (JSON)', data=json.dumps(export, ensure_ascii=False, indent=2), file_name='qualification_records.json', mime='application/json')
with tabs[3]:
    st.write('**Research data:** fictional multilingual CVs; controlled educational glossary inspired by ELM.')
    st.write('**Document processing:** Apache Tika with optional Tesseract OCR (local mode).')
    st.write('**Privacy:** Python pattern rules; spaCy local language models (local mode).')
    st.write('**Extraction:** '+ ('transparent example parser in demo mode.' if DEMO else 'Qwen3-8B through local vLLM.'))
    st.write('**Terminology:** glossary alias matching; BGE-M3 similarity retrieval in local mode, with optional PostgreSQL/pgvector.')
    st.write('**Validation and interface:** Pydantic, Python rules, optional FastAPI endpoint, Streamlit.')
