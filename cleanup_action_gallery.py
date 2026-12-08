import streamlit as st
from supabase import create_client

supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_SERVICE_ROLE_KEY"]
)

files = [
    "0068a5d9-e11d-48fb-9655-7084451f4cd8/31bc08c921d440c1a26d7dac6f7ef9c6.jpg",
    "0068a5d9-e11d-48fb-9655-7084451f4cd8/5823995b21654aa5aebfceeb72480ec4.jpg",
    "0068a5d9-e11d-48fb-9655-7084451f4cd8/03ad96dd986a43d68d26d84029555d7e.jpg",
    "0068a5d9-e11d-48fb-9655-7084451f4cd8/4841c4e1306d4a32865c8f74aa30169d.mp4",
]

result = supabase.storage.from_("action-gallery").remove(files)

print("Deleted files:", result)
