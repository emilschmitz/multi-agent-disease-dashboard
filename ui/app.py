import streamlit as st
import folium
from streamlit_folium import st_folium
from db.storage import Storage
from agents.orchestrator import Orchestrator
from agents.extractor import ExtractionAgent
import pandas as pd

# Page config
st.set_page_config(page_title="Pandemic Early Warning Dashboard", layout="wide")

# Brutalist Design CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&display=swap');
    
    html, body, [class*="st-"] {
        font-family: 'JetBrains+Mono', monospace;
        color: #000 !important;
    }
    
    .stApp {
        background-color: #fff;
    }
    
    /* Headers */
    h1, h2, h3 {
        text-transform: uppercase;
        letter-spacing: -1px;
        border-bottom: 2px solid #000;
        padding-bottom: 10px;
    }
    
    /* 1px Black Borders */
    .stTextInput > div > div > input {
        border: 1px solid #000 !important;
        border-radius: 0px !important;
    }
    
    div[data-testid="stMetric"] {
        border: 1px solid #000;
        padding: 10px;
        background-color: #f0f0f0;
    }
    
    .stButton > button {
        border: 2px solid #000 !important;
        border-radius: 0px !important;
        background-color: #fff !important;
        color: #000 !important;
        font-weight: bold;
        text-transform: uppercase;
    }
    
    .stButton > button:hover {
        background-color: #000 !important;
        color: #fff !important;
    }
    
    /* Hide Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# Data Initialization
storage = Storage()
if 'sources' not in st.session_state:
    st.session_state.sources = storage.load_sources()
if 'places' not in st.session_state:
    st.session_state.places = storage.load_places()

# Sidebar / Header
st.title("Pandemic Early Warning")
col1, col2 = st.columns([2, 1])

with col1:
    search_query = st.text_input("Disease Search / Query", placeholder="e.g. unknown disease outbreak in Burundi")
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("RUN RESEARCH AGENTS", use_container_width=True):
            with st.spinner("Agents are researching..."):
                extractor = ExtractionAgent()
                new_sources = extractor.search_and_extract(search_query)
                st.session_state.sources = new_sources
                storage.save_sources(new_sources)
                
                orchestrator = Orchestrator(new_sources)
                orchestrator.build_tree()
                new_places = orchestrator.get_places()
                st.session_state.places = new_places
                storage.save_places(new_places)
                st.rerun()
    with col_b:
        if st.button("START NEW RUN (CLEAR)", use_container_width=True):
            storage.clear_all()
            st.session_state.sources = []
            st.session_state.places = []
            st.rerun()

# Layout
left_col, right_col = st.columns([3, 1])

with left_col:
    # Map
    m = folium.Map(location=[0, 20], zoom_start=3, tiles="CartoDB positron")
    
    # Filter places based on zoom
    # We get the zoom level from st_folium
    zoom_level = 3 # default
    
    # We'll dynamically determine visible nodes by traversing from root
    # depending on zoom level to ensure parent and child are never shown at the same time.
    def get_visible_places(places, zoom):
        places_by_id = {p.id: p for p in places}
        
        # Start at World
        world = next((p for p in places if p.id == "place_world"), None)
        if not world:
            return places # Fallback if no world root
            
        visible = []
        
        def traverse(node):
            if not node.children:
                visible.append(node)
                return
                
            # zoom threshold based on distance from leaf. 
            # e.g., leaf (0), distance 1 (1), distance 2 (2), distance 3 (3)
            # distance 3 (continent) should expand when zoom is ~4
            # distance 2 (country) should expand when zoom is ~6
            # distance 1 (province) should expand when zoom is ~8
            # distance 0 (city) leaf
            # Let's map distance to expand threshold
            # Threshold to expand = 10 - node.leaf_distance * 2  (just as an example logic)
            # Or simpler:
            # node.leaf_distance 3: threshold 4
            # node.leaf_distance 2: threshold 6
            # node.leaf_distance 1: threshold 8
            # node.leaf_distance 0: leaf (always shown)
            
            threshold = 10 - node.leaf_distance * 2
            
            # We always expand World
            if node.id == "place_world":
                threshold = 0
            
            if zoom < threshold:
                visible.append(node)
            else:
                for child_id in node.children:
                    if child_id in places_by_id:
                        traverse(places_by_id[child_id])
                        
        traverse(world)
        return visible

    # Use session state to keep track of zoom for the first render
    if 'zoom' not in st.session_state:
        st.session_state.zoom = 3

    visible_places = get_visible_places(st.session_state.places, st.session_state.zoom)
    
    # Add pins to map
    for place in visible_places:
        if place.lat != 0 and place.lon != 0:
            color = "red" if place.confirmed_cases_agg > 0 else "orange"
            folium.CircleMarker(
                location=[place.lat, place.lon],
                radius=min(20, max(5, place.suspected_cases_agg / 10)),
                popup=f"{place.name}: {place.confirmed_cases_agg} confirmed, {place.suspected_cases_agg} suspected",
                color=color,
                fill=True,
                fill_color=color,
                tooltip=place.name
            ).add_to(m)

    # Handle map updates
    map_data = st_folium(m, width="100%", height=600, key="main_map")
    if map_data and map_data.get("zoom"):
        if map_data["zoom"] != st.session_state.zoom:
            st.session_state.zoom = map_data["zoom"]
            st.rerun()

with right_col:
    st.subheader("Place Info")
    # Show info for a selected place or the top-level
    selected_place = None
    if map_data and map_data.get("last_object_clicked_popup"):
        popup_text = map_data["last_object_clicked_popup"]
        name = popup_text.split(":")[0]
        selected_place = next((p for p in st.session_state.places if p.name == name), None)
    
    if selected_place:
        st.markdown(f"### **{selected_place.name}**")
        st.metric("Suspected Cases", selected_place.suspected_cases_agg)
        st.metric("Confirmed Cases", selected_place.confirmed_cases_agg)
        
        st.markdown("#### Sources Used")
        for src_used in selected_place.sources_used:
            source = next((s for s in st.session_state.sources if s.id == src_used.source_id), None)
            if source:
                with st.expander(f"{source.source_name} ({src_used.action})"):
                    st.write(f"**Title:** {source.title}")
                    st.write(f"**Comment:** {src_used.comment}")
                    st.link_button("View Source", source.url)
    else:
        st.info("Click a pin on the map to see details.")

# Timeline Tab
st.divider()
st.subheader("Events Timeline")
all_extracted = []
for s in st.session_state.sources:
    for c in s.extracted_cases:
        all_extracted.append({
            "Source": s.source_name,
            "Place": c.place_qualified_name,
            "Suspected": c.suspected_cases,
            "Confirmed": c.confirmed_cases,
            "Comment": c.comment,
            "URL": s.url
        })

if all_extracted:
    df = pd.DataFrame(all_extracted)
    st.table(df)
