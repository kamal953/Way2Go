# Way2Go – AI-Powered Travel Planner

Way2Go is an AI-powered travel platform that provides personalized destination and activity recommendations, optimized itineraries, and adaptive trip planning based on user preferences, budget, time, and real-time conditions.

The platform combines Large Language Models (LLMs), web research, route information, and automated budget calculations to generate multiple personalized travel plans.

## Features

- **AI-Powered Travel Planning:** Generates personalized travel plans based on user requirements.
- **Smart Route Research:** Retrieves route information and distance using OpenStreetMap.
- **Transportation Research:** Finds available transportation options and fare information.
- **Hotel Research:** Searches for accommodation options based on user preferences.
- **Sightseeing Recommendations:** Discovers attractions and activities at the destination.
- **Budget Calculation:** Calculates estimated trip expenses across transportation, accommodation, food, and sightseeing.
- **Multiple Travel Plans:** Generates alternative plans to help users compare travel options.
- **AI Itinerary Generation:** Organizes researched information into structured travel plans.
- **Final Plan Validation:** Reviews and validates generated travel plans before returning results.

## Tech Stack

### Frontend
- React.js
- Vite
- JavaScript
- CSS
- Tailwind CSS

### Backend
- Python
- FastAPI
- LangGraph
- LangChain

### AI & External Services
- Groq – Large Language Model inference
- Tavily – Web search and research
- OpenStreetMap – Route and geographic information
- OSRM – Route and distance calculations
- Overpass API – Geographic and point-of-interest data

## System Architecture

Way2Go follows a modular, agent-based architecture in which specialized services collect travel information and AI agents coordinate the planning process.

```text
                 User Requirements
                        |
                        v
                  Master Agent
                        |
           +------------+------------+
           |            |            |
           v            v            v
       Route        Transport      Hotel
      Research      Research      Research
           |            |            |
           +------------+------------+
                        |
                        v
                 Explore Research
                        |
                        v
                 Budget Calculator
                        |
                        v
                 Itinerary Agent
                        |
                        v
                Final Review Agent
                        |
                        v
                  Travel Plans
                        |
                        v
                  React Frontend
```

### AI Agents and Services

| Component | Responsibility |
|---|---|
| Master Agent | Analyzes travel requirements and coordinates research |
| Route Service | Retrieves route and distance information |
| Transport Service | Researches transportation options and fares |
| Hotel Service | Finds accommodation options |
| Explore Service | Researches sightseeing attractions and activities |
| Budget Calculator | Calculates estimated travel expenses |
| Itinerary Agent | Generates structured travel plans using AI |
| Final Review Agent | Reviews and validates generated plans |
| LangGraph Workflow | Coordinates the complete planning process |

## Project Structure

```text
Way2Go/
│
├── backend/
│   ├── agents/
│   │   ├── model.py
│   │   ├── master_agent.py
│   │   ├── itinerary_agent.py
│   │   └── final_review_agent.py
│   │
│   ├── services/
│   │   ├── route_service.py
│   │   ├── transport_service.py
│   │   ├── hotel_service.py
│   │   ├── explore_service.py
│   │   └── budget_calculator.py
│   │
│   ├── tools/
│   │   └── web_search.py
│   │
│   ├── workflow/
│   │   ├── state.py
│   │   └── travel_graph.py
│   │
│   ├── main.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   │
│   ├── index.html
│   └── package.json
│
└── README.md
```

## Installation and Setup

### Prerequisites

Make sure you have installed:

- Python 3.10 or higher
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/kamal953/Way2Go.git
cd Way2Go
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create and activate a virtual environment:

**Windows PowerShell**
```powershell
python -m venv venv
venv\Scripts\activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file inside the `backend` directory:

```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Obtain API keys from:

- Groq: https://console.groq.com/keys
- Tavily: https://app.tavily.com/

### 4. Start the Backend

From the backend directory, run:

```bash
python -m uvicorn main:app --reload
```

Backend API:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 5. Frontend Setup

Open a new terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install frontend dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Frontend application:

```text
http://localhost:5173
```

## How It Works

1. Users enter their travel requirements, including origin, destination, travel dates, number of travellers, budget, transportation preferences, accommodation preferences, and interests.
2. The Master Agent analyzes the requirements and coordinates the research workflow.
3. Specialized services collect route, transportation, accommodation, and sightseeing information.
4. The Budget Calculator processes available cost information.
5. The Itinerary Agent generates multiple alternative travel plans.
6. The Final Review Agent reviews the generated plans.
7. The frontend displays the resulting travel plans for comparison.

## Future Enhancements

- Live transportation availability and booking integration.
- Real-time hotel availability and reservation integration.
- Weather-aware itinerary recommendations.
- Interactive maps and route visualization.
- User accounts and saved travel plans.
- More advanced budget optimization.
- Dynamic itinerary updates based on changing travel conditions.

## License

This project is developed for educational and demonstration purposes.

---

**Way2Go – Plan Smarter. Travel Better.**