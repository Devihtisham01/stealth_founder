from flask import Flask, render_template, request, jsonify, redirect
import json
import os
from collections import defaultdict
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

class DataLoader:
    """Load and structure data from the AI Founder Detection pipeline"""
    
    def __init__(self):
        self.founders = []
        self.startups = []
        self.matches = []
        self.founders_by_id = {}
        self.startups_by_id = {}
        self.matches_by_founder = defaultdict(list)
        self.matches_by_startup = defaultdict(list)  # NEW: For startup mode
        self.load_data()
    
    def load_data(self):
        """Load all data files"""
        try:
            # Load qualified founders
            founders_file = 'data/processed/potential_founders.json'
            if os.path.exists(founders_file):
                with open(founders_file, 'r', encoding='utf-8') as f:
                    self.founders = json.load(f)
                    self.founders_by_id = {f['pdl_id']: f for f in self.founders}
                    app.logger.info(f"Loaded {len(self.founders)} potential founders")
            
            # Load qualified startups
            startups_file = 'data/processed/qualified_startups.json'
            if os.path.exists(startups_file):
                with open(startups_file, 'r', encoding='utf-8') as f:
                    self.startups = json.load(f)
                    self.startups_by_id = {s['id']: s for s in self.startups}
                    app.logger.info(f"Loaded {len(self.startups)} qualified startups")
            
            # Load employment matches
            matches_file = 'data/results/employment_matches.jsonl'
            if os.path.exists(matches_file):
                with open(matches_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        if line.strip():
                            match = json.loads(line)
                            self.matches.append(match)
                            founder_id = match['founder']['pdl_id']
                            startup_id = match['startup']['id']
                            self.matches_by_founder[founder_id].append(match)
                            self.matches_by_startup[startup_id].append(match)  # NEW: Index by startup
                app.logger.info(f"Loaded {len(self.matches)} employment matches")
            
        except Exception as e:
            app.logger.error(f"Error loading data: {e}")
    
    def get_founders_with_matches(self):
        """Get founders who have startup matches"""
        founders_with_matches = []
        
        for founder in self.founders:
            founder_id = founder['pdl_id']
            matches = self.matches_by_founder.get(founder_id, [])
            
            if matches:
                # Sort matches by confidence score
                sorted_matches = sorted(matches, key=lambda x: x['confidence_score'], reverse=True)
                
                # Prepare founder data
                founder_data = {
                    'id': founder_id,
                    'full_name': founder.get('full_name', 'Unknown'),
                    'first_name': founder.get('first_name', ''),
                    'last_name': founder.get('last_name', ''),
                    'founder_score': founder.get('founder_score', 0),
                    'last_big_tech_departure_date': founder.get('last_big_tech_departure_date', {}),
                    'current_company': founder.get('current_company', {}),
                    'location': founder.get('location', {}),
                    'linkedin_url': founder.get('linkedin_url', ''),
                    'qualification_reasons': founder.get('qualification_reasons', []),
                    'matched_startups': sorted_matches,
                    'total_matches': len(matches),
                    'highest_confidence': max(m['confidence_score'] for m in matches)
                }
                founders_with_matches.append(founder_data)
        
        return founders_with_matches
    
    def get_startups_with_matches(self):
        """NEW: Get startups who have founder matches"""
        startups_with_matches = []
        
        for startup in self.startups:
            startup_id = startup['id']
            matches = self.matches_by_startup.get(startup_id, [])
            
            if matches:
                # Sort matches by confidence score
                sorted_matches = sorted(matches, key=lambda x: x['confidence_score'], reverse=True)
                
                # Prepare startup data
                startup_data = {
                    'id': startup_id,
                    'name': startup.get('name', 'Unknown'),
                    'display_name': startup.get('display_name', startup.get('name', 'Unknown')),
                    'founded': startup.get('founded', 0),
                    'industry': startup.get('industry', 'Unknown'),
                    'size': startup.get('size', 'Unknown'),
                    'employee_count': startup.get('employee_count', 0),
                    'tech_score': startup.get('tech_score', 0),
                    'location': startup.get('location', {}),
                    'website': startup.get('website', ''),
                    'summary': startup.get('summary', ''),
                    'qualification_reasons': startup.get('qualification_reasons', []),
                    'matched_founders': sorted_matches,
                    'total_matches': len(matches),
                    'highest_confidence': max(m['confidence_score'] for m in matches)
                }
                startups_with_matches.append(startup_data)
        
        return startups_with_matches
    
    def get_founder_by_id(self, founder_id):
        """Get detailed founder information with matches"""
        founder = self.founders_by_id.get(founder_id)
        if not founder:
            return None
        
        matches = self.matches_by_founder.get(founder_id, [])
        sorted_matches = sorted(matches, key=lambda x: x['confidence_score'], reverse=True)
        
        return {
            'id': founder_id,
            'full_name': founder.get('full_name', 'Unknown'),
            'first_name': founder.get('first_name', ''),
            'last_name': founder.get('last_name', ''),
            'founder_score': founder.get('founder_score', 0),
            'last_big_tech_departure_date': founder.get('last_big_tech_departure_date', {}),
            'current_company': founder.get('current_company', {}),
            'location': founder.get('location', {}),
            'skills': founder.get('skills', []),
            'education': founder.get('education', []),
            'linkedin_url': founder.get('linkedin_url', ''),
            'qualification_reasons': founder.get('qualification_reasons', []),
            'matched_startups': sorted_matches
        }
    
    def get_startup_by_id(self, startup_id):
        """NEW: Get detailed startup information with matches"""
        startup = self.startups_by_id.get(startup_id)
        if not startup:
            return None
        
        matches = self.matches_by_startup.get(startup_id, [])
        sorted_matches = sorted(matches, key=lambda x: x['confidence_score'], reverse=True)
        
        return {
            'id': startup_id,
            'name': startup.get('name', 'Unknown'),
            'display_name': startup.get('display_name', startup.get('name', 'Unknown')),
            'founded': startup.get('founded', 0),
            'industry': startup.get('industry', 'Unknown'),
            'size': startup.get('size', 'Unknown'),
            'employee_count': startup.get('employee_count', 0),
            'tech_score': startup.get('tech_score', 0),
            'location': startup.get('location', {}),
            'website': startup.get('website', ''),
            'summary': startup.get('summary', ''),
            'qualification_reasons': startup.get('qualification_reasons', []),
            'matched_founders': sorted_matches
        }
    
    def get_company_list(self):
        """Get list of companies for filtering"""
        companies = set()
        
        for founder in self.founders:
            # Add last big tech company
            departure = founder.get('last_big_tech_departure_date', {})
            if departure.get('company'):
                companies.add(departure['company'])
            
            # Add current company
            current = founder.get('current_company', {})
            if current.get('name'):
                companies.add(current['name'])
        
        return sorted(list(companies))
    
    def get_industry_list(self):
        """NEW: Get list of industries for filtering startups"""
        industries = set()
        
        for startup in self.startups:
            if startup.get('industry'):
                industries.add(startup['industry'])
        
        return sorted(list(industries))

# Initialize data loader
data_loader = DataLoader()

@app.route('/')
def index():
    """Main dashboard showing potential founders or startups based on mode"""
    mode = request.args.get("mode", "founders")  # Default to founders mode
    selected_filter = request.args.get("filter", None)
    confidence_filter = request.args.get("confidence", "all")
    
    if mode == "startups":
        # Startup mode - show startups with matched founders
        items = data_loader.get_startups_with_matches()
        filter_options = data_loader.get_industry_list()
        
        # Filter by industry
        if selected_filter:
            items = [item for item in items if item.get('industry') == selected_filter]
        
        # Filter by confidence level
        if confidence_filter != "all":
            if confidence_filter == "high":
                items = [item for item in items if item['highest_confidence'] >= 85]
            elif confidence_filter == "medium":
                items = [item for item in items if 70 <= item['highest_confidence'] < 85]
            elif confidence_filter == "low":
                items = [item for item in items if item['highest_confidence'] < 70]
        
        # Sort by highest confidence match
        items.sort(key=lambda x: x['highest_confidence'], reverse=True)
        
    else:
        # Founders mode - show founders with matched startups
        items = data_loader.get_founders_with_matches()
        filter_options = data_loader.get_company_list()
        
        # Filter by company
        if selected_filter:
            filtered_items = []
            for item in items:
                departure = item.get('last_big_tech_departure_date', {})
                current = item.get('current_company', {})
                
                if (departure.get('company') == selected_filter or 
                    current.get('name') == selected_filter):
                    filtered_items.append(item)
            items = filtered_items
        
        # Filter by confidence level
        if confidence_filter != "all":
            if confidence_filter == "high":
                items = [item for item in items if item['highest_confidence'] >= 85]
            elif confidence_filter == "medium":
                items = [item for item in items if 70 <= item['highest_confidence'] < 85]
            elif confidence_filter == "low":
                items = [item for item in items if item['highest_confidence'] < 70]
        
        # Sort by highest confidence match
        items.sort(key=lambda x: x['highest_confidence'], reverse=True)
    
    # Statistics
    stats = {
        'total_founders': len(data_loader.founders),
        'founders_with_matches': len(data_loader.get_founders_with_matches()),
        'total_startups': len(data_loader.startups),
        'startups_with_matches': len(data_loader.get_startups_with_matches()),
        'total_matches': len(data_loader.matches),
        'high_confidence_matches': len([m for m in data_loader.matches if m['confidence_score'] >= 85])
    }
    
    return render_template("index.html", 
                         items=items,
                         mode=mode,
                         filter_options=filter_options, 
                         selected_filter=selected_filter,
                         confidence_filter=confidence_filter,
                         stats=stats)

@app.route('/founder/<founder_id>')
def founder_detail(founder_id):
    """Detailed view of a specific founder and their matched startups"""
    founder = data_loader.get_founder_by_id(founder_id)
    
    if not founder:
        return "Founder not found", 404
    
    return render_template("founder.html", founder=founder)

@app.route('/startup/<startup_id>')
def startup_detail(startup_id):
    """NEW: Detailed view of a specific startup and their matched founders"""
    startup = data_loader.get_startup_by_id(startup_id)
    
    if not startup:
        return "Startup not found", 404
    
    return render_template("startup.html", startup=startup)

@app.route('/api/stats')
def api_stats():
    """API endpoint for dashboard statistics"""
    stats = {
        'total_founders': len(data_loader.founders),
        'founders_with_matches': len(data_loader.get_founders_with_matches()),
        'total_startups': len(data_loader.startups),
        'startups_with_matches': len(data_loader.get_startups_with_matches()),
        'total_matches': len(data_loader.matches),
        'high_confidence_matches': len([m for m in data_loader.matches if m['confidence_score'] >= 85]),
        'medium_confidence_matches': len([m for m in data_loader.matches if 70 <= m['confidence_score'] < 85]),
        'low_confidence_matches': len([m for m in data_loader.matches if m['confidence_score'] < 70])
    }
    return jsonify(stats)

@app.route('/refresh')
def refresh_data():
    """Refresh data from files"""
    global data_loader
    data_loader = DataLoader()
    return "Data refreshed successfully!"

if __name__ == "__main__":
    app.run(debug=True)