import mysql.connector
import os
from flask import Flask, render_template_string, request, redirect, url_for, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user

# --- Configuration ---
app = Flask(__name__)
# IMPORTANT: Set a secret key for session management and security
app.config['SECRET_KEY'] = 'your_super_secret_key_change_me' # **Change this in production!**

# MySQL Configuration
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Password',
    'database': 'farmer_db'
}
app.config['DEBUG'] = True 

# --- Flask-Login Setup ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' 
login_manager.login_message_category = 'info'

class User(UserMixin):
    """User class for Flask-Login"""
    def __init__(self, id, username, role):
        self.id = id
        self.username = username
        self.role = role

@login_manager.user_loader
def load_user(user_id):
    """Callback for loading a user from a session."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, username, role FROM users WHERE id = %s", (user_id,))
    user_data = cursor.fetchone()
    cursor.close()
    conn.close()
    if user_data:
        return User(user_data['id'], user_data['username'], user_data['role'])
    return None

# --- Database Helper Functions ---

def create_database_if_not_exists():
    """Create the database if it doesn't exist."""
    try:
        config = MYSQL_CONFIG.copy()
        config.pop('database', None)
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_CONFIG['database']}")
        print(f"Database '{MYSQL_CONFIG['database']}' created or already exists.")
        cursor.close()
        conn.close()
        
    except mysql.connector.Error as e:
        print(f"Error creating database: {e}")
        pass

def get_db_connection():
    """Returns a connection to the MySQL database."""
    try:
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        return conn
    except mysql.connector.Error as e:
        print(f"Error connecting to MySQL: {e}")
        raise

def init_db():
    """Initializes the database tables and populates seed data."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Table 1: Stores farmer input
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS farmers_data (
            id INT AUTO_INCREMENT PRIMARY KEY,
            soil_type VARCHAR(255) NOT NULL,
            land_size DECIMAL(10,2) NOT NULL,
            climate_region VARCHAR(255) NOT NULL,
            water_availability VARCHAR(255) NOT NULL,
            suggested_crop VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Table 2: User table 
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(80) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            role ENUM('Normal', 'Admin') NOT NULL DEFAULT 'Normal',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Check if a default admin exists, create one if not
    cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
    if cursor.fetchone()[0] == 0:
        admin_password_hash = generate_password_hash('adminpass') # Default password is 'adminpass'
        cursor.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)",
            ('admin', admin_password_hash, 'Admin')
        )
        conn.commit()
        print("Default 'admin' user created with password 'adminpass'.")

    # Table 3: Predefined Crop Suggestions and Steps
    cursor.execute('DROP TABLE IF EXISTS crop_suggestions')
    
    cursor.execute('''
        CREATE TABLE crop_suggestions (
            crop_id INT AUTO_INCREMENT PRIMARY KEY,
            crop_name VARCHAR(255) NOT NULL UNIQUE,
            required_soil_type VARCHAR(255) NOT NULL,
            required_climate_region VARCHAR(255) NOT NULL,
            water_requirement VARCHAR(255) NOT NULL,
            step_1 TEXT,
            step_2 TEXT,
            step_3 TEXT,
            step_4 TEXT,
            step_5 TEXT,
            step_6 TEXT,
            crop_info TEXT,
            crop_type VARCHAR(255),
            maturity_days INT
        )
    ''')
    
    # --- Expanded Seed Data (30+ Crops) ---
    seed_data = [
        # Cereal Crops
        ('Wheat', 'Loamy', 'Temperate', 'Medium', 
         'Deep plowing and soil preparation in late autumn', 
         'Sow certified seeds in straight rows using seed drill', 
         'Apply first irrigation at crown root initiation stage', 
         'Weed control and balanced nutrient management',
         'Monitor for rust and other diseases',
         'Harvest when grains are hard and stalks turn golden',
         'Wheat is a staple cereal crop rich in carbohydrates. Ideal for temperate regions with moderate water. High yield potential with proper management. Requires cool temperatures (15-20°C) for optimal growth.',
         'Cereal', 120),

        ('Rice', 'Clayey', 'Tropical', 'High', 
         'Puddle the soil to create soft, impermeable bed', 
         'Transplant 25-30 day old seedlings into puddled field', 
         'Maintain 5-10 cm standing water throughout growth', 
         'Apply balanced NPK fertilizer at different stages',
         'Control stem borers and blast disease',
         'Drain field 10 days before harvesting',
         'Rice is the primary staple food for billions. Requires warm temperatures (20-35°C) and abundant water for optimal growth. High yielding with proper water management.',
         'Cereal', 150),

        ('Maize', 'Sandy Loam', 'Subtropical', 'Medium', 
         'Prepare fine, well-drained seedbed', 
         'Plant seeds 5-6 cm deep at monsoon onset', 
         'Weeding and balanced fertilizer application', 
         'Irrigation at critical growth stages',
         'Control corn borers and armyworms',
         'Harvest when husks turn brown and kernels hard',
         'Versatile crop for food, feed, and industrial use. Good drought tolerance and high yield potential. Grows well in warm conditions (18-27°C).',
         'Cereal', 100),

        ('Barley', 'Loamy', 'Temperate', 'Low', 
         'Soil preparation with organic matter incorporation', 
         'Sow in well-drained fields with proper spacing', 
         'Apply nitrogen fertilizer during tillering stage', 
         'Monitor for powdery mildew and rust',
         'Weed control in early stages',
         'Harvest at physiological maturity',
         'Barley is adaptable to various conditions, used for food, feed, and brewing. More drought tolerant than wheat. Ideal for cool climates.',
         'Cereal', 110),

        ('Oats', 'Loamy', 'Temperate', 'Medium', 
         'Prepare seedbed with good tilth', 
         'Sow seeds at 2-3 cm depth in rows', 
         'Apply balanced NPK nutrition', 
         'Irrigation during dry spells',
         'Control rust diseases',
         'Harvest when grains are firm and dry',
         'Oats are nutritious cereals ideal for cool climates. Excellent for soil health and animal feed. Rich in fiber and protein.',
         'Cereal', 105),

        # Pulses and Legumes
        ('Soybean', 'Loamy', 'Temperate', 'Medium', 
         'Field preparation with good drainage system', 
         'Treat seeds with rhizobium culture before sowing', 
         'Weed management during first 45 days', 
         'Apply phosphorus-rich fertilizer',
         'Control girdle beetle and other pests',
         'Harvest when pods turn brown and dry',
         'High-protein legume for oil extraction and animal feed. Improves soil fertility through nitrogen fixation. Grows in warm conditions (20-30°C).',
         'Pulse', 95),

        ('Chickpea', 'Sandy Loam', 'Temperate', 'Low', 
         'Deep plowing for better moisture conservation', 
         'Sow with proper spacing in well-drained soil', 
         'Weed control during initial growth stage', 
         'Apply balanced fertilizer',
         'Control pod borer infestation',
         'Harvest when plants turn yellow and pods mature',
         'Nutritious pulse crop with excellent drought tolerance. Important protein source in vegetarian diets. Improves soil health.',
         'Pulse', 115),

        ('Lentil', 'Loamy', 'Temperate', 'Low', 
         'Prepare fine, well-leveled seedbed', 
         'Sow in well-drained soil with proper spacing', 
         'Weed management in early stages', 
         'Inoculate with rhizobium culture',
         'Monitor for diseases',
         'Harvest when pods mature and turn brown',
         'Small but highly nutritious pulse crop. Excellent for crop rotation and soil health improvement. Good for dryland farming.',
         'Pulse', 100),

        ('Green Gram', 'Sandy Loam', 'Tropical', 'Low', 
         'Prepare field with good tilth', 
         'Sow treated seeds with proper spacing', 
         'Weed control during initial period', 
         'Efficient water management',
         'Pest control measures',
         'Harvest when pods turn black',
         'Short duration pulse crop with good nutritional value. Highly tolerant to drought conditions. Good for intercropping.',
         'Pulse', 75),

        ('Black Gram', 'Loamy', 'Tropical', 'Medium', 
         'Proper soil preparation', 
         'Seed treatment before sowing', 
         'Weed management in early growth', 
         'Balanced fertilizer application',
         'Disease and pest control',
         'Harvest at full maturity stage',
         'Important pulse crop in tropical regions. Rich in protein, minerals, and dietary fiber. Good for soil enrichment.',
         'Pulse', 85),

        # Oilseeds
        ('Groundnut', 'Sandy', 'Tropical', 'Low', 
         'Prepare fine seedbed with good tilth', 
         'Sow seeds at 5-6 cm depth with spacing', 
         'Earthing up during peg formation stage', 
         'Apply gypsum for better pod development',
         'Control leaf spot diseases',
         'Harvest when leaves turn yellow',
         'Oilseed crop rich in protein and high-quality oil. Excellent for dryland farming and soil improvement through nitrogen fixation.',
         'Oilseed', 125),

        ('Sunflower', 'Well-drained', 'Temperate', 'Medium', 
         'Deep plowing for root development', 
         'Sow with proper spacing in rows', 
         'Weed control during initial growth', 
         'Balanced nutrient management',
         'Bird protection during maturity',
         'Harvest when back of head turns yellow',
         'Important oilseed crop with high oil content. Excellent for crop rotation. Tolerant to drought conditions.',
         'Oilseed', 110),

        ('Mustard', 'Loamy', 'Temperate', 'Low', 
         'Field preparation with good tilth', 
         'Sow seeds in rows with proper spacing', 
         'Thinning and weeding operations', 
         'Apply sulfur for oil quality',
         'Aphid control measures',
         'Harvest when pods turn yellow',
         'Cool season oilseed crop with high oil content. Tolerant to frost and drought conditions. Good for crop rotation.',
         'Oilseed', 140),

        ('Sesame', 'Sandy Loam', 'Tropical', 'Low', 
         'Prepare fine tilth seedbed', 
         'Broadcast or sow in rows as per region', 
         'Weed control in early stages', 
         'Apply balanced fertilization',
         'Control capsule borer',
         'Harvest when lower leaves start falling',
         'Ancient oilseed crop with high-quality oil. Highly drought resistant and short duration. Rich in antioxidants.',
         'Oilseed', 90),

        # Vegetables
        ('Tomato', 'Clay Loam', 'Subtropical', 'High', 
         'Prepare raised beds with organic manure', 
         'Transplant 4-5 week old healthy seedlings', 
         'Staking and pruning for better growth', 
         'Apply calcium to prevent blossom end rot',
         'Control tomato fruit borer and late blight',
         'Harvest fruits at mature green or ripe stage',
         'Popular vegetable rich in vitamins and antioxidants. Requires careful water and nutrient management. Grows in warm conditions (18-27°C).',
         'Vegetable', 85),

        ('Potato', 'Loamy', 'Temperate', 'Medium', 
         'Prepare ridges and furrows properly', 
         'Plant certified seed potatoes with sprouts', 
         'Earthing up to protect developing tubers', 
         'Apply potash for better tuber development',
         'Control potato beetles and blight disease',
         'Harvest when vines dry up',
         'Important tuber crop with high nutritional value. Requires cool temperatures (15-20°C) for proper tuber formation. Rich in carbohydrates.',
         'Vegetable', 110),

        ('Onion', 'Sandy Loam', 'Temperate', 'Medium', 
         'Prepare fine tilth with well-decomposed FYM', 
         'Transplant seedlings or sow seeds directly', 
         'Regular weeding and irrigation management', 
         'Apply sulfur for better flavor and storage',
         'Control thrips and purple blotch',
         'Harvest when tops fall over naturally',
         'Essential bulb vegetable for flavoring and medicinal use. Requires well-drained soil and moderate water. Prefers cool weather (13-24°C).',
         'Vegetable', 120),

        ('Cabbage', 'Loamy', 'Temperate', 'High', 
         'Prepare raised beds with proper drainage', 
         'Transplant healthy seedlings with spacing', 
         'Regular irrigation to maintain moisture', 
         'Apply balanced fertilization',
         'Control diamond back moth and caterpillars',
         'Harvest when heads become firm and compact',
         'Cool season vegetable with high nutritional value. Requires consistent moisture and cool temperatures for proper head formation.',
         'Vegetable', 95),

        ('Carrot', 'Sandy Loam', 'Temperate', 'Medium', 
         'Deep soil preparation for root development', 
         'Sow seeds directly in well-prepared beds', 
         'Thinning of plants for proper spacing', 
         'Apply potassium for better root quality',
         'Control root fly infestation',
         'Harvest when roots reach maturity size',
         'Root vegetable rich in beta-carotene and vitamins. Requires deep, loose soil for proper root development. Prefers cool weather.',
         'Vegetable', 80),

        ('Cauliflower', 'Loamy', 'Temperate', 'High', 
         'Prepare nursery for seedling production', 
         'Transplant seedlings at 4-5 week stage', 
         'Regular watering for proper growth', 
         'Apply boron for better curd formation',
         'Control caterpillar infestation',
         'Harvest when curds become compact',
         'Cool season vegetable requiring careful temperature management. Sensitive to temperature fluctuations during curd formation.',
         'Vegetable', 105),

        # Fruits
        ('Banana', 'Loamy', 'Tropical', 'High', 
         'Prepare pits with organic matter and FYM', 
         'Plant tissue culture plants or sword suckers', 
         'Regular irrigation and mulching practice', 
         'Apply potassium for fruit development',
         'Control sigatoka leaf spot and bunchy top',
         'Harvest when fingers become plump',
         'Tropical fruit crop with high economic value. Requires warm temperatures (25-30°C) and abundant water. High yielding with proper care.',
         'Fruit', 365),

        ('Mango', 'Well-drained', 'Tropical', 'Medium', 
         'Prepare large pits with organic matter', 
         'Plant grafted plants during rainy season', 
         'Training and pruning for shape management', 
         'Apply balanced nutrition',
         'Fruit fly management and control',
         'Harvest at proper maturity stage',
         'King of fruits with wide adaptability. Long-lived trees with high yield potential. Requires warm climate and well-drained soil.',
         'Fruit', 1825),

        ('Citrus', 'Well-drained', 'Subtropical', 'Medium', 
         'Pit preparation with proper dimensions', 
         'Plant healthy, certified saplings', 
         'Regular irrigation establishment', 
         'Micronutrient management',
         'Control citrus canker and greening',
         'Harvest at color break stage',
         'Important fruit group including oranges, lemons, and limes. Requires well-drained soil and moderate climate. Rich in vitamin C.',
         'Fruit', 1095),

        ('Papaya', 'Sandy Loam', 'Tropical', 'Medium', 
         'Prepare pits with farmyard manure', 
         'Plant healthy seedlings with spacing', 
         'Regular watering for establishment', 
         'Apply balanced fertilization',
         'Control viral diseases and pests',
         'Harvest when color changes to yellow',
         'Fast-growing tropical fruit with high nutritional value. Excellent for intercropping. Rich in papain enzyme and vitamins.',
         'Fruit', 270),

        ('Guava', 'Well-drained', 'Tropical', 'Low', 
         'Pit preparation with organic matter', 
         'Plant grafted plants for early fruiting', 
         'Training young plants for proper shape', 
         'Apply balanced fertilizer',
         'Control fruit fly and other pests',
         'Harvest when fruits mature',
         'Hardy fruit crop adaptable to various conditions. Rich in vitamin C and antioxidants. Tolerant to drought conditions.',
         'Fruit', 730),

        # Commercial Crops
        ('Cotton', 'Black', 'Tropical', 'Medium', 
         'Deep plowing before rainy season', 
         'Sow with proper spacing in rows', 
         'Weed management in early stages', 
         'Apply potassium for fiber quality',
         'Bollworm control and management',
         'Pick cotton when bolls fully open',
         'Important fiber crop for textile industry. Requires warm climate and careful pest management. Long duration crop.',
         'Commercial', 180),

        ('Sugarcane', 'Clayey', 'Tropical', 'High', 
         'Deep tillage for root development', 
         'Plant cane setts in furrows', 
         'Weed control and trash mulching', 
         'Nitrogen management in split doses',
         'Pest monitoring and control',
         'Harvest at proper maturity',
         'Important cash crop for sugar production. Requires tropical climate and abundant water. Long duration crop (10-12 months).',
         'Commercial', 365),

        ('Tobacco', 'Sandy Loam', 'Subtropical', 'Medium', 
         'Prepare nursery beds for seedlings', 
         'Transplant seedlings at proper stage', 
         'Topping and desuckering operations', 
         'Potassium nutrition for quality',
         'Disease control measures',
         'Harvest leaf by leaf at maturity',
         'Commercial crop requiring careful cultivation practices and post-harvest management. Sensitive to water stress.',
         'Commercial', 120),

        ('Jute', 'Alluvial', 'Tropical', 'High', 
         'Proper land preparation', 
         'Broadcast seeds at recommended rate', 
         'Weed control in early growth', 
         'Nitrogen application for growth',
         'Pest management practices',
         'Harvest at early flowering stage',
         'Important fiber crop for packaging industry. Requires high rainfall and alluvial soil. Golden fiber with multiple uses.',
         'Commercial', 110),

        # Spices
        ('Chili', 'Loamy', 'Subtropical', 'Medium', 
         'Nursery preparation for seedlings', 
         'Transplant seedlings after 4-5 weeks', 
         'Staking support for plant growth', 
         'Apply magnesium for better fruit set',
         'Control thrips and fruit rot',
         'Harvest fruits in multiple pickings',
         'Important spice crop with high economic value. Requires warm conditions and careful harvesting. Rich in capsaicin.',
         'Spice', 105),

        ('Turmeric', 'Loamy', 'Tropical', 'High', 
         'Prepare beds with proper drainage', 
         'Plant rhizomes with buds facing up', 
         'Mulching to conserve moisture', 
         'Organic manuring for better growth',
         'Control rhizome rot disease',
         'Harvest when leaves dry up',
         'Important spice and medicinal plant. Requires warm, humid climate with good rainfall. Rich in curcumin.',
         'Spice', 270),

        ('Ginger', 'Loamy', 'Tropical', 'High', 
         'Prepare raised beds for drainage', 
         'Plant seed rhizomes with buds', 
         'Mulching and weeding operations', 
         'Organic nutrition management',
         'Control soft rot disease',
         'Harvest at maturity stage',
         'Valuable spice crop with medicinal properties. Requires warm, humid conditions with good organic matter. Sensitive to waterlogging.',
         'Spice', 240),

        ('Coriander', 'Loamy', 'Temperate', 'Medium', 
         'Prepare fine seedbed for sowing', 
         'Sow seeds at proper depth', 
         'Thinning for proper plant spacing', 
         'Nitrogen application for growth',
         'Aphid control measures',
         'Harvest when plants mature',
         'Important leafy spice and condiment. Quick growing crop with multiple uses. Requires cool weather for good growth.',
         'Spice', 50),

        # Additional Crops
        ('Cucumber', 'Sandy Loam', 'Subtropical', 'High', 
         'Prepare mounds or ridges for planting', 
         'Sow seeds directly in prepared beds', 
         'Training on trellis for better yield', 
         'Balanced fertilization program',
         'Control powdery mildew disease',
         'Harvest regularly for continuous yield',
         'Popular vegetable for salads and pickles. Requires warm temperatures and consistent moisture. High yielding with proper care.',
         'Vegetable', 65),

        ('Brinjal', 'Loamy', 'Tropical', 'Medium', 
         'Nursery preparation for seedlings', 
         'Transplant healthy seedlings', 
         'Staking support if needed', 
         'Fertilizer management for growth',
         'Control fruit borer infestation',
         'Regular picking of mature fruits',
         'Important vegetable crop with good yield potential. Tolerant to various soil conditions. Continuous harvesting possible.',
         'Vegetable', 90)
    ]
    
    # Insert seed data
    for data in seed_data:
        # Check if crop already exists to avoid duplicates on re-init
        cursor.execute("SELECT COUNT(*) FROM crop_suggestions WHERE crop_name = %s", (data[0],))
        if cursor.fetchone()[0] == 0:
            cursor.execute('''
                INSERT INTO crop_suggestions 
                (crop_name, required_soil_type, required_climate_region, water_requirement, 
                 step_1, step_2, step_3, step_4, step_5, step_6, crop_info, crop_type, maturity_days)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', data)

    conn.commit()
    cursor.close()
    conn.close()
    print("Database initialized successfully with 30+ crops and users table!")

# Initialize the database when the script starts
try:
    print("Checking database existence and initializing tables...")
    create_database_if_not_exists()
    init_db() 
        
except mysql.connector.Error as e:
    print(f"FATAL ERROR: Could not initialize database. {e}")

# --- Core Logic: Suggest Crop ---

def suggest_crops_flexible(soil, climate, water):
    """Flexible crop suggestion that finds best matches with scoring system."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM crop_suggestions')
    all_crops = cursor.fetchall()
    cursor.close()
    conn.close()
    
    scored_crops = []
    
    for crop in all_crops:
        score = 0
        
        # Score soil match (Exact match is high, partial match is medium)
        required_soils = crop['required_soil_type'].lower().split(', ')
        soil_l = soil.lower()
        
        if soil_l in required_soils:
            score += 3
        elif any(s.lower() in soil_l or soil_l in s.lower() for s in required_soils):
            score += 1.5
        
        # Score climate match (Exact match is high, compatible climate is medium)
        if crop['required_climate_region'] == climate:
            score += 3
        elif (climate == 'Subtropical' and crop['required_climate_region'] in ['Tropical', 'Temperate']):
            score += 2
        elif (climate == 'Temperate' and crop['required_climate_region'] in ['Subtropical']):
            score += 2
        elif (climate == 'Tropical' and crop['required_climate_region'] in ['Subtropical']):
            score += 2
        
        # Score water match (Exact match is high, adjacent levels are medium)
        if crop['water_requirement'] == water:
            score += 3
        elif water == 'Medium' and crop['water_requirement'] in ['High', 'Low']:
            score += 2
        elif water == 'High' and crop['water_requirement'] == 'Medium':
            score += 2
        elif water == 'Low' and crop['water_requirement'] == 'Medium':
            score += 2
        
        # Bonus points for versatile crops (as originally defined)
        versatile_crops = ['Maize', 'Tomato', 'Potato', 'Soybean', 'Chickpea']
        if crop['crop_name'] in versatile_crops:
            score += 1
        
        # Only include crops with a meaningful score
        if score > 0:
            scored_crops.append({
                'crop': crop,
                'score': score
            })
    
    # Sort by score descending
    scored_crops.sort(key=lambda x: x['score'], reverse=True)
    return [item['crop'] for item in scored_crops[:5]]  # Return top 5 matches
    
# ----------------------------------------------------------------------
# --- HTML Styles & Templates Definitions ---
# ----------------------------------------------------------------------

# --- Global HTML Styles & Shared Templates ---
HTML_GLOBAL_STYLES = '''
        /* General Setup */
        :root {
            --primary: #2E7D32;
            --primary-dark: #1B5E20;
            --primary-light: #4CAF50;
            --secondary: #FF6F00;
            --accent: #FFA000;
            --text: #2E3A48;
            --text-light: #6B7280;
            --background: #F8FAFC;
            --white: #FFFFFF;
            --border: #E2E8F0;
            --shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
            --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
            --warning-bg: #FFF3CD;
            --warning-border: #FFC107;
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
            background: linear-gradient(135deg, #e0f2f1 0%, #b2ebf2 100%);
            min-height: 100vh;
            color: var(--text);
            line-height: 1.6;
        }

        .app-container {
            min-height: 100vh;
            display: flex;
            flex-direction: column;
        }

        /* Header */
        .header {
            background: var(--white);
            box-shadow: var(--shadow);
            padding: 1rem 0;
            position: sticky;
            top: 0;
            z-index: 100;
        }

        .nav-container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .logo {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            font-size: 1.75rem; 
            font-weight: 800; 
            color: var(--primary-dark);
            text-decoration: none; 
        }

        .logo-icon {
            font-size: 2.25rem;
            color: var(--secondary); 
        }

        .nav-links {
            display: flex;
            gap: 1.5rem;
            align-items: center;
        }

        .nav-link {
            text-decoration: none;
            color: var(--text);
            font-weight: 500;
            padding: 0.5rem;
            border-radius: 8px;
            transition: all 0.3s ease;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .nav-link:hover {
            color: var(--primary);
            background: var(--background);
        }
        
        /* Main Content */
        .main-content {
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 4rem 2rem; 
            background: url('data:image/svg+xml;utf8,<svg width="100" height="100" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><g fill="%23d4e4e3" fill-opacity="0.2"><path d="M0 0h50v50H0zM50 50h50v50H50z"/><path d="M50 0h50v50H50zM0 50h50v50H0z" transform="translate(25 25) rotate(45)"/></g></svg>');
        }

        .hero-section {
            max-width: 550px; 
            width: 100%;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 2rem;
        }

        .hero-card, .admin-card, .auth-card {
            background: var(--white);
            border-radius: 25px; 
            padding: 3rem 4rem; 
            box-shadow: var(--shadow-lg);
            border: 1px solid var(--border);
        }

        .hero-header {
            text-align: center;
            margin-bottom: 3rem;
        }
        
        .auth-card {
            max-width: 450px;
            padding: 2.5rem;
        }
        
        .auth-header {
            text-align: center;
            margin-bottom: 2rem;
        }

        .hero-icon {
            font-size: 3.5rem;
            color: var(--primary-dark);
            margin-bottom: 1rem;
        }

        .hero-title, .auth-title {
            font-size: 2.2rem;
            font-weight: 700;
            color: var(--primary-dark);
            margin-bottom: 0.5rem;
        }
        
        .auth-title {
            font-size: 2rem;
        }

        .hero-subtitle, .auth-subtitle {
            color: var(--text-light);
            font-size: 1.1rem;
        }

        /* Form Styles */
        .form-group {
            margin-bottom: 1.75rem;
        }

        .form-label {
            display: block;
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: var(--text);
            display: flex;
            align-items: center;
            gap: 0.75rem;
            font-size: 1.05rem;
        }

        .form-label i {
            color: var(--secondary);
            width: 20px;
            font-size: 1.15rem;
        }

        .form-select, .form-input, .form-textarea {
            width: 100%;
            padding: 1rem 1.25rem;
            border: 1px solid var(--border);
            border-radius: 10px;
            font-size: 1rem;
            transition: all 0.3s ease;
            background: var(--background);
            color: var(--text);
        }
        
        .form-input, .form-textarea {
            appearance: none;
        }

        .form-select {
            background-image: url('data:image/svg+xml;charset=US-ASCII,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%22292.4%22%20height%3D%22292.4%22%3E%3Cpath%20fill%3D%22%232E7D32%22%20d%3D%22M287%20286.7c-.8.8-1.8%201.2-2.9%201.2-1.1%200-2.1-.4-2.9-1.2L146.2%20159.2%208.4%20286.7c-.8.8-1.8%201.2-2.9%201.2-1.1%200-2.1-.4-2.9-1.2-.8-.8-1.2-1.8-1.2-2.9%200-1.1.4-2.1%201.2-2.9L143.3%20153.3%205.5%2025.8c-.8-.8-1.2-1.8-1.2-2.9%200-1.1.4-2.1%201.2-2.9L146.2%2012.3%20287%20286.7z%22%2F%3E%3C%2Fsvg%3E');
            background-repeat: no-repeat;
            background-position: right 1.25rem top 50%;
            background-size: 0.65rem auto;
            appearance: none;
        }

        .form-select:focus, .form-input:focus, .form-textarea:focus {
            outline: none;
            border-color: var(--primary-light);
            background: var(--white);
            box-shadow: 0 0 0 4px rgba(46, 125, 50, 0.1); 
        }

        .form-textarea {
            min-height: 100px;
            resize: vertical;
        }

        .submit-btn {
            width: 100%;
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: var(--white);
            padding: 1.25rem 2rem;
            border: none;
            border-radius: 15px; 
            font-size: 1.15rem;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.3s ease;
            margin-top: 1.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.75rem;
            box-shadow: var(--shadow);
        }

        .submit-btn:hover {
            transform: translateY(-3px); 
            box-shadow: 0 10px 20px rgba(46, 125, 50, 0.3);
        }
        
        /* Auth Styles */
        .auth-link {
            display: block;
            text-align: center;
            margin-top: 1.5rem;
            font-size: 0.95rem;
            color: var(--primary);
            text-decoration: none;
            font-weight: 600;
        }
        
        .auth-link:hover {
            text-decoration: underline;
        }
        
        /* Message Flashing Styles */
        .flash-messages {
            max-width: 1200px;
            margin: 0 auto;
            padding: 1rem 2rem 0;
        }
        
        .flash {
            padding: 1rem;
            margin-bottom: 1rem;
            border-radius: 8px;
            font-weight: 600;
            border: 1px solid transparent;
        }

        .flash.success {
            background-color: #D4EDDA;
            color: #155724;
            border-color: #C3E6CB;
        }

        .flash.danger, .flash.error {
            background-color: #F8D7DA;
            color: #721C24;
            border-color: #F5C6CB;
        }
        
        .flash.info {
            background-color: #CCE5FF;
            color: #004085;
            border-color: #B8DAFF;
        }
        
        /* Admin Add Crop Specific Styles */
        .admin-card {
            max-width: 800px;
            padding: 3rem;
            margin: 2rem auto;
        }
        .form-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1.5rem 2rem;
        }
        .full-width {
            grid-column: 1 / -1;
        }
        .steps-group {
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 1.5rem;
            margin-bottom: 2rem;
            background: var(--background);
            margin-top: 2rem;
        }
        .steps-group h3 {
            margin-top: 0;
            margin-bottom: 1rem;
            color: var(--secondary);
            font-weight: 700;
            font-size: 1.25rem;
        }
        
        /* Edit Button in All Crops */
        .edit-btn {
            background: var(--secondary);
            color: var(--white);
            padding: 0.5rem 1rem;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 600;
            margin-top: 10px;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            transition: background 0.2s;
        }
        .edit-btn:hover {
            background: var(--accent);
        }
'''

HEADER_NAV_TEMPLATE = '''
        <header class="header">
            <nav class="nav-container">
                <a href="/" class="logo">
                    <i class="fas fa-seedling logo-icon"></i>
                    <span>AgroMind</span>
                </a>
                <div class="nav-links">
                    <a href="/" class="nav-link">
                        <i class="fas fa-home"></i>
                        Home
                    </a>
                    <a href="/all-crops" class="nav-link">
                        <i class="fas fa-list"></i>
                        Crop Database
                    </a>
                    {% if current_user.is_authenticated and current_user.role == 'Admin' %}
                    <a href="/admin/add-crop" class="nav-link" style="color: var(--secondary);">
                        <i class="fas fa-plus-circle"></i>
                        Add Crop
                    </a>
                    {% endif %}
                    
                    {% if current_user.is_authenticated %}
                    <a href="/logout" class="nav-link" style="color: #D32F2F;">
                        <i class="fas fa-sign-out-alt"></i>
                        Logout ({{ current_user.username }})
                    </a>
                    {% else %}
                    <a href="/login" class="nav-link" style="color: var(--primary-dark);">
                        <i class="fas fa-sign-in-alt"></i>
                        Login
                    </a>
                    {% endif %}
                </div>
            </nav>
        </header>
'''

FLASH_MESSAGES_TEMPLATE = '''
        <div class="flash-messages">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                        <div class="flash {{ category }}">{{ message }}</div>
                    {% endfor %}
                {% endif %}
            {% endwith %}
        </div>
'''

# --- Route-Specific Templates (Using concatenation to avoid f-string issues) ---

INPUT_FORM_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AgriSmart - Professional Crop Advisor</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
''' + HTML_GLOBAL_STYLES + '''
        /* Page specific styles here if needed */
        .quick-actions {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1rem;
            margin-top: 2rem;
        }

        .quick-action {
            display: flex;
            flex-direction: column; 
            align-items: center;
            justify-content: center;
            padding: 1.25rem 1rem;
            background: var(--background);
            border: 2px solid var(--border);
            border-radius: 12px;
            text-decoration: none;
            color: var(--text);
            font-weight: 600;
            transition: all 0.3s ease;
            font-size: 0.95rem;
        }

        .quick-action i {
            font-size: 1.5rem;
            color: var(--secondary);
            margin-bottom: 0.5rem;
        }

        .quick-action:hover {
            border-color: var(--secondary);
            color: var(--primary-dark);
            background: #fff8e1; 
            transform: scale(1.03);
        }
        
        @media (max-width: 768px) {
            .nav-links {
                display: none; 
            }
            .hero-card {
                padding: 2rem;
                margin: 1rem;
            }
            .quick-actions {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
''' + HEADER_NAV_TEMPLATE + FLASH_MESSAGES_TEMPLATE + '''
        <main class="main-content">
            <div class="hero-section">
                <div class="hero-card">
                    <div class="hero-header">
                        <div class="hero-icon">
                            <i class="fas fa-tractor"></i>
                        </div>
                        <h1 class="hero-title">Smart Crop Advisor</h1>
                        <p class="hero-subtitle">Get professional crop recommendations based on your farm conditions</p>
                    </div>

                    <form method="POST">
                        <div class="form-group">
                            <label class="form-label">
                                <i class="fas fa-mountain"></i>
                                Soil Type
                            </label>
                            <select class="form-select" name="soil_type" required>
                                <option value="" disabled selected>Select your dominant soil type...</option>
                                <option value="Loamy">Loamy (Well-balanced, ideal for most crops)</option>
                                <option value="Sandy Loam">Sandy Loam (Good drainage, common for vegetables)</option>
                                <option value="Clayey">Clayey (Heavy, high water retention)</option>
                                <option value="Black">Black (Volcanic, rich in nutrients, good for cotton)</option>
                                <option value="Sandy">Sandy (Fast-draining, light texture)</option>
                                <option value="Well-drained">Well-drained (Optimal for fruit and tree crops)</option>
                                <option value="Alluvial">Alluvial (River deposits, highly fertile)</option>
                            </select>
                        </div>

                        <div class="form-group">
                            <label class="form-label">
                                <i class="fas fa-ruler-combined"></i>
                                Land Size (Acres)
                            </label>
                            <input type="number" class="form-input" name="land_size" step="0.01" min="0.01" 
                                   placeholder="Enter the total cultivable area" required>
                        </div>

                        <div class="form-group">
                            <label class="form-label">
                                <i class="fas fa-cloud-sun"></i>
                                Climate Region
                            </label>
                            <select class="form-select" name="climate_region" required>
                                <option value="" disabled selected>Select your climate region...</option>
                                <option value="Temperate">Temperate (Cool climate with distinct seasons)</option>
                                <option value="Tropical">Tropical (Hot and humid, year-round growth)</option>
                                <option value="Subtropical">Subtropical (Warm, supports diverse crops)</option>
                            </select>
                        </div>

                        <div class="form-group">
                            <label class="form-label">
                                <i class="fas fa-tint"></i>
                                Water Availability
                            </label>
                            <select class="form-select" name="water_availability" required>
                                <option value="" disabled selected>Select water availability...</option>
                                <option value="High">High (Reliable irrigation/high rainfall)</option>
                                <option value="Medium">Medium (Moderate rainfall, partial irrigation)</option>
                                <option value="Low">Low (Rainfed farming, drought-tolerant crops best)</option>
                            </select>
                        </div>

                        <button type="submit" class="submit-btn">
                            <i class="fas fa-search"></i>
                            Analyze & Get Recommendations
                        </button>
                    </form>

                    <div class="quick-actions">
                        <a href="/all-crops" class="quick-action">
                            <i class="fas fa-database"></i>
                            Browse All Crops
                        </a>
                        <a href="/popular" class="quick-action">
                            <i class="fas fa-chart-line"></i>
                            View Statistics
                        </a>
                    </div>
                </div>
            </div>
        </main>

        <footer class="footer">
            <div class="footer-content">
                <p>&copy; 2025 AgroMind Crop Advisor. Database Management System Project.</p>
            </div>
        </footer>
    </div>
</body>
</html>
'''

RESULTS_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Crop Recommendations - AgroMind</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
''' + HTML_GLOBAL_STYLES + '''
        /* Results Specific Styles */
        .main-content {
            padding: 2rem 0;
            background: none; /* Remove background pattern for results page */
        }

        .results-header {
            text-align: center;
            margin-bottom: 3rem;
            color: var(--primary-dark);
        }

        .results-icon {
            font-size: 4rem;
            margin-bottom: 1rem;
            color: var(--primary);
        }

        .results-title {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
        }

        .results-subtitle {
            font-size: 1.2rem;
            opacity: 0.9;
            color: var(--text);
        }

        .summary-card {
            background: var(--white);
            border-radius: 20px;
            padding: 2.5rem;
            margin-bottom: 3rem;
            box-shadow: var(--shadow-lg);
            border: 1px solid var(--border);
        }
        
        .summary-header {
            display: flex;
            align-items: center;
            gap: 1rem;
            margin-bottom: 2rem;
            border-bottom: 2px solid var(--border);
            padding-bottom: 0.75rem;
        }

        .summary-icon {
            font-size: 2rem;
            color: var(--primary-dark);
        }

        .summary-title {
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--primary-dark);
        }

        .farm-details {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
        }

        .detail-card {
            display: flex;
            align-items: center;
            gap: 1rem;
            padding: 1.25rem;
            background: var(--background);
            border-radius: 12px;
            border-left: 5px solid var(--primary-light);
            box-shadow: var(--shadow);
        }

        .detail-icon {
            width: 45px;
            height: 45px;
            background: var(--primary);
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--white);
            font-size: 1.1rem;
            flex-shrink: 0;
        }

        .detail-content h3 {
            color: var(--text-light);
            font-size: 0.85rem;
            margin-bottom: 0.25rem;
            font-weight: 500;
        }

        .detail-content p {
            font-weight: 700;
            color: var(--text);
            font-size: 1.1rem;
        }
        
        .crops-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 2rem;
        }

        .crop-card {
            background: var(--white);
            border-radius: 20px;
            overflow: hidden;
            box-shadow: var(--shadow-lg);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
            border: 1px solid var(--border);
        }

        .crop-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 15px 30px rgba(0, 0, 0, 0.1);
        }

        .crop-card.best-match {
            border: 4px solid var(--secondary);
            transform: scale(1.03);
            box-shadow: 0 20px 40px rgba(255, 111, 0, 0.2);
        }

        .crop-header {
            padding: 2rem;
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: var(--white);
            text-align: center;
            position: relative;
        }

        .crop-card.best-match .crop-header {
            background: linear-gradient(135deg, var(--secondary), var(--accent));
        }
        
        .match-badge {
            position: absolute;
            top: 1rem;
            right: 1rem;
            background: rgba(255, 255, 255, 0.3);
            color: var(--primary-dark);
            padding: 0.4rem 1rem;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 700;
            backdrop-filter: blur(5px);
        }

        .crop-card.best-match .match-badge {
            color: var(--secondary);
            background: var(--white);
            border: 1px solid var(--secondary);
            font-size: 0.9rem;
        }

        .crop-name {
            font-size: 2rem;
            font-weight: 800;
            margin-bottom: 0.5rem;
        }

        .crop-type {
            font-size: 1rem;
            background: rgba(0, 0, 0, 0.2);
            padding: 0.3rem 1rem;
            border-radius: 15px;
            display: inline-block;
            font-weight: 600;
        }
        
        .crop-content {
            padding: 2rem;
        }
        
        .crop-info {
            background: var(--warning-bg);
            padding: 1.5rem;
            border-radius: 12px;
            margin-bottom: 1.5rem;
            border-left: 5px solid var(--warning-border);
            font-size: 0.95rem;
            line-height: 1.5;
        }
        
        .crop-details {
            display: grid;
            gap: 1rem;
            margin-bottom: 2rem;
        }

        .detail-row {
            display: flex;
            align-items: center;
            gap: 1rem;
            padding: 1rem;
            background: var(--background);
            border-radius: 10px;
            border: 1px solid var(--border);
        }
        
        /* Steps */
        .steps-section {
            margin-top: 2rem;
            border: 1px solid var(--border);
            border-radius: 15px;
            overflow: hidden;
        }

        .steps-header-toggle {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 1.5rem;
            background: var(--background);
            cursor: pointer;
            font-size: 1.25rem;
            font-weight: 700;
            color: var(--primary-dark);
            transition: background 0.3s ease;
        }
        
        .steps-list {
            list-style: none;
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.5s ease-in-out;
            padding: 0 1rem;
        }
        
        .steps-list.active {
            max-height: 1000px;
            padding: 1rem;
            background: var(--white);
        }

        .step-item {
            display: flex;
            align-items: flex-start;
            gap: 1rem;
            margin-bottom: 1rem;
            padding: 1.2rem;
            background: var(--background);
            border-radius: 10px;
            border-left: 3px solid var(--primary-light);
        }

        .step-number {
            background: var(--primary);
            color: var(--white);
            width: 25px;
            height: 25px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            flex-shrink: 0;
            font-size: 0.8rem;
        }
        
        .action-buttons {
            display: flex;
            gap: 1.5rem;
            justify-content: center;
            margin-top: 3rem;
            flex-wrap: wrap;
        }

        .btn {
            padding: 1rem 2rem;
            border: none;
            border-radius: 15px;
            font-weight: 700;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.75rem;
            transition: all 0.3s ease;
            cursor: pointer;
            font-size: 1.05rem;
        }
        
        .btn-primary {
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: var(--white);
            box-shadow: 0 5px 15px rgba(46, 125, 50, 0.2);
        }

        .btn-secondary {
            background: var(--white);
            color: var(--primary-dark);
            border: 2px solid var(--primary-light);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.05);
        }
        
        .no-results {
            background: var(--white);
            border-radius: 20px;
            padding: 4rem;
            text-align: center;
            box-shadow: var(--shadow-lg);
            margin-bottom: 2rem;
            border: 2px dashed var(--secondary);
        }
        
        @media (max-width: 768px) {
            .farm-details {
                grid-template-columns: 1fr;
            }
            .crops-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="app-container">
''' + HEADER_NAV_TEMPLATE + FLASH_MESSAGES_TEMPLATE + '''
        <main class="main-content">
            <div class="container">
                <div class="results-header">
                    <div class="results-icon">
                        <i class="fas fa-chart-line"></i>
                    </div>
                    <h1 class="results-title">Crop Recommendations</h1>
                    <p class="results-subtitle">Professional analysis based on your farm conditions</p>
                </div>

                <div class="summary-card">
                    <div class="summary-header">
                        <i class="fas fa-tractor summary-icon"></i>
                        <h2 class="summary-title">Your Farm Profile</h2>
                    </div>
                    <div class="farm-details">
                        <div class="detail-card">
                            <div class="detail-icon">
                                <i class="fas fa-mountain"></i>
                            </div>
                            <div class="detail-content">
                                <h3>Soil Type</h3>
                                <p>{{ farmer.soil_type }}</p>
                            </div>
                        </div>
                        <div class="detail-card">
                            <div class="detail-icon">
                                <i class="fas fa-cloud-sun"></i>
                            </div>
                            <div class="detail-content">
                                <h3>Climate Region</h3>
                                <p>{{ farmer.climate_region }}</p>
                            </div>
                        </div>
                        <div class="detail-card">
                            <div class="detail-icon">
                                <i class="fas fa-tint"></i>
                            </div>
                            <div class="detail-content">
                                <h3>Water Availability</h3>
                                <p>{{ farmer.water_availability }}</p>
                            </div>
                        </div>
                        <div class="detail-card">
                            <div class="detail-icon">
                                <i class="fas fa-ruler-combined"></i>
                            </div>
                            <div class="detail-content">
                                <h3>Land Size</h3>
                                <p>{{ "{:.2f}".format(farmer.land_size) }} Acres</p>
                            </div>
                        </div>
                    </div>
                </div>

                {% if crops %}
                <div class="recommendations-section">
                    <div class="section-header">
                        <h2 class="section-title">Top Recommended Crops</h2>
                        <p class="section-subtitle">We found {{ crops|length }} highly suitable crops for your farm.</p>
                    </div>

                    <div class="crops-grid">
                        {% for crop in crops %}
                        <div class="crop-card {% if loop.first %}best-match{% endif %}">
                            <div class="crop-header">
                                <div class="match-badge">
                                    {% if loop.first %}
                                    ⭐⭐ BEST MATCH
                                    {% else %}
                                    👍 Recommended
                                    {% endif %}
                                </div>
                                <div class="crop-name">{{ crop.crop_name }}</div>
                                <div class="crop-type">{{ crop.crop_type }}</div>
                            </div>
                            
                            <div class="crop-content">
                                <div class="crop-info">
                                    <p>{{ crop.crop_info }}</p>
                                </div>
                                
                                <div class="crop-details">
                                    <div class="detail-row">
                                        <i class="fas fa-mountain"></i>
                                        <div>
                                            <strong>Preferred Soil:</strong> {{ crop.required_soil_type }}
                                        </div>
                                    </div>
                                    <div class="detail-row">
                                        <i class="fas fa-cloud-sun"></i>
                                        <div>
                                            <strong>Ideal Climate:</strong> {{ crop.required_climate_region }}
                                        </div>
                                    </div>
                                    <div class="detail-row">
                                        <i class="fas fa-tint"></i>
                                        <div>
                                            <strong>Water Needs:</strong> {{ crop.water_requirement }}
                                        </div>
                                    </div>
                                    <div class="detail-row">
                                        <i class="fas fa-calendar-day"></i>
                                        <div>
                                            <strong>Maturity Period:</strong> {{ crop.maturity_days }} days
                                        </div>
                                    </div>
                                </div>
                                
                                <div class="steps-section">
                                    <div class="steps-header-toggle" onclick="toggleSteps(this)">
                                        <span><i class="fas fa-list-ol"></i> 6-Step Growing Guide</span>
                                        <i class="fas fa-chevron-down"></i>
                                    </div>
                                    <ol class="steps-list">
                                        {% if crop.step_1 %}<li class="step-item"><div class="step-number">1</div><div class="step-content">{{ crop.step_1 }}</div></li>{% endif %}
                                        {% if crop.step_2 %}<li class="step-item"><div class="step-number">2</div><div class="step-content">{{ crop.step_2 }}</div></li>{% endif %}
                                        {% if crop.step_3 %}<li class="step-item"><div class="step-number">3</div><div class="step-content">{{ crop.step_3 }}</div></li>{% endif %}
                                        {% if crop.step_4 %}<li class="step-item"><div class="step-number">4</div><div class="step-content">{{ crop.step_4 }}</div></li>{% endif %}
                                        {% if crop.step_5 %}<li class="step-item"><div class="step-number">5</div><div class="step-content">{{ crop.step_5 }}</div></li>{% endif %}
                                        {% if crop.step_6 %}<li class="step-item"><div class="step-number">6</div><div class="step-content">{{ crop.step_6 }}</div></li>{% endif %}
                                    </ol>
                                </div>
                            </div>
                        </div>
                        {% endfor %}
                    </div>
                </div>
                {% else %}
                <div class="no-results">
                    <div class="no-results-icon">
                        <i class="fas fa-exclamation-triangle"></i>
                    </div>
                    <h2 class="no-results-title">No Strong Matches Found</h2>
                    <p class="no-results-text">
                        We couldn't find crops with a high compatibility score for your specific conditions. 
                        Try adjusting your inputs (e.g., choose a more versatile soil type like 'Loamy' or 'Well-drained') or check out all available crops in our database.
                    </p>
                    <div class="action-buttons">
                        <a href="/" class="btn btn-primary">
                            <i class="fas fa-edit"></i>
                            Adjust Inputs
                        </a>
                        <a href="/all-crops" class="btn btn-secondary">
                            <i class="fas fa-list"></i>
                            View All Crops
                        </a>
                    </div>
                </div>
                {% endif %}

                <div class="action-buttons">
                    <a href="/" class="btn btn-primary">
                        <i class="fas fa-arrow-left"></i>
                        Start New Recommendation
                    </a>
                </div>
            </div>
        </main>

        <footer class="footer">
            <div class="footer-content">
                <p>&copy; 2024 AgroMind Crop Advisor. Professional agricultural guidance for modern farming.</p>
            </div>
        </footer>
    </div>
    
    <script>
        function toggleSteps(element) {
            const stepsList = element.nextElementSibling;
            const icon = element.querySelector('i:last-child');

            stepsList.classList.toggle('active');
            element.classList.toggle('active');

            if (stepsList.classList.contains('active')) {
                stepsList.style.maxHeight = stepsList.scrollHeight + "px";
            } else {
                stepsList.style.maxHeight = "0";
            }
        }
        
        document.addEventListener('DOMContentLoaded', () => {
            document.querySelectorAll('.steps-list').forEach(list => {
                list.style.maxHeight = '0';
            });
        });
    </script>
</body>
</html>
'''

ALL_CROPS_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Crop Database - AgroMind</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
''' + HTML_GLOBAL_STYLES + '''
        /* All Crops Specific Styles */
        .main-content {
            padding: 2rem 0;
            background: none;
        }
        
        .page-header {
            text-align: center;
            margin-bottom: 3rem;
            color: var(--primary-dark);
        }

        .page-icon {
            font-size: 4rem;
            margin-bottom: 1rem;
            color: var(--primary);
        }

        .page-title {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
        }
        
        .back-btn {
            display: inline-flex;
            align-items: center;
            gap: 0.75rem;
            padding: 0.75rem 1.5rem; 
            background: var(--white);
            color: var(--primary-dark);
            text-decoration: none;
            border-radius: 10px;
            font-weight: 600;
            margin-bottom: 2rem;
            transition: all 0.3s ease;
            box-shadow: var(--shadow);
            border: 1px solid var(--border);
        }

        .back-btn:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-lg);
            background: var(--background);
        }
        
        .search-container {
            margin-bottom: 3rem;
        }

        .search-box {
            width: 100%;
            padding: 1.25rem 1.5rem;
            border: none;
            border-radius: 15px;
            font-size: 1.1rem;
            box-shadow: var(--shadow-lg);
            background: var(--white);
            transition: box-shadow 0.3s ease;
        }
        
        .search-box:focus {
            outline: none;
            box-shadow: 0 0 0 4px rgba(46, 125, 50, 0.1), var(--shadow-lg);
        }

        .crops-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
            gap: 2rem;
        }

        .crop-card {
            background: var(--white);
            border-radius: 20px;
            padding: 2rem;
            box-shadow: var(--shadow-lg);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
            border: 1px solid var(--border);
            position: relative; /* Added for edit button positioning */
        }
        
        .crop-header {
            display: flex;
            align-items: center;
            gap: 1rem;
            margin-bottom: 1.5rem;
            border-bottom: 1px dashed var(--border);
            padding-bottom: 1rem;
        }

        .crop-icon {
            width: 50px;
            height: 50px;
            background: linear-gradient(135deg, var(--primary), var(--primary-light));
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--white);
            font-size: 1.25rem;
            flex-shrink: 0;
        }

        .crop-title-group {
            flex-grow: 1;
        }

        .crop-name {
            font-size: 1.4rem;
            font-weight: 700;
            color: var(--primary-dark);
            line-height: 1.2;
        }

        .crop-type {
            background: var(--secondary);
            color: var(--white);
            padding: 0.2rem 0.6rem;
            border-radius: 15px;
            font-size: 0.75rem;
            font-weight: 600;
            margin-top: 0.25rem;
            display: inline-block;
        }
        
        .crop-details {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0.75rem;
            margin-bottom: 1.5rem;
        }

        .detail-item {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            padding: 0.75rem;
            background: var(--background);
            border-radius: 10px;
            font-size: 0.9rem;
            border: 1px solid var(--border);
        }
        
        .crop-info {
            background: var(--warning-bg);
            padding: 1.25rem;
            border-radius: 12px;
            border-left: 4px solid var(--warning-border);
            font-size: 0.9rem;
            line-height: 1.5;
            margin-bottom: 1.5rem; /* Space before the edit button */
        }
        
        /* New Edit button style for All Crops page */
        .admin-actions {
            display: flex;
            justify-content: flex-end;
            margin-top: 1rem;
        }
        
        .edit-btn {
            background: var(--secondary);
            color: var(--white);
            padding: 0.5rem 1rem;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 600;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            transition: background 0.2s;
            font-size: 0.95rem;
        }
        .edit-btn:hover {
            background: var(--accent);
        }

        @media (max-width: 768px) {
            .crops-grid {
                grid-template-columns: 1fr;
            }
            .crop-details {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="app-container">
''' + HEADER_NAV_TEMPLATE + FLASH_MESSAGES_TEMPLATE + '''
        <main class="main-content">
            <div class="container">
                <div class="page-header">
                    <div class="page-icon">
                        <i class="fas fa-database"></i>
                    </div>
                    <h1 class="page-title">Crop Database</h1>
                    <p class="page-subtitle">Complete information for {{ crops|length }} agricultural crops</p>
                </div>

                <a href="/" class="back-btn">
                    <i class="fas fa-arrow-left"></i>
                    Back to Crop Advisor
                </a>

                <div class="search-container">
                    <input type="text" id="search" class="search-box" placeholder="🔍 Search crops by name, type, soil, climate, or water requirement...">
                </div>

                <div class="crops-grid">
                    {% for crop in crops %}
                    <div class="crop-card" data-search="{{ crop.crop_name.lower() }} {{ crop.crop_type.lower() }} {{ crop.required_soil_type.lower() }} {{ crop.required_climate_region.lower() }} {{ crop.water_requirement.lower() }} {{ crop.crop_info.lower() }}">
                        <div class="crop-header">
                            <div class="crop-icon">
                                <i class="fas fa-seedling"></i>
                            </div>
                            <div class="crop-title-group">
                                <div class="crop-name">{{ crop.crop_name }}</div>
                                <div class="crop-type">{{ crop.crop_type }}</div>
                            </div>
                        </div>
                        
                        <div class="crop-details">
                            <div class="detail-item">
                                <i class="fas fa-mountain"></i>
                                <span><strong>Soil:</strong> {{ crop.required_soil_type }}</span>
                            </div>
                            <div class="detail-item">
                                <i class="fas fa-cloud-sun"></i>
                                <span><strong>Climate:</strong> {{ crop.required_climate_region }}</span>
                            </div>
                            <div class="detail-item">
                                <i class="fas fa-tint"></i>
                                <span><strong>Water:</strong> {{ crop.water_requirement }}</span>
                            </div>
                            <div class="detail-item">
                                <i class="fas fa-calendar-day"></i>
                                <span><strong>Maturity:</strong> {{ crop.maturity_days }} days</span>
                            </div>
                        </div>
                        
                        <div class="crop-info">
                            {{ crop.crop_info }}
                        </div>
                        
                        {% if current_user.is_authenticated and current_user.role == 'Admin' %}
                        <div class="admin-actions">
                            <a href="{{ url_for('edit_crop', crop_id=crop.crop_id) }}" class="edit-btn">
                                <i class="fas fa-edit"></i> Edit Crop
                            </a>
                        </div>
                        {% endif %}
                    </div>
                    {% endfor %}
                </div>
            </div>
        </main>

        <footer class="footer">
            <div class="footer-content">
                <p>&copy; 2024 AgroMind Crop Advisor. Professional agricultural guidance for modern farming.</p>
            </div>
        </footer>
    </div>

    <script>
        document.getElementById('search').addEventListener('input', function(e) {
            const searchTerm = e.target.value.toLowerCase();
            const cropCards = document.querySelectorAll('.crop-card');
            
            cropCards.forEach(card => {
                const searchData = card.getAttribute('data-search');
                if (searchData.includes(searchTerm)) {
                    card.style.display = 'block';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    </script>
</body>
</html>
'''

LOGIN_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Login - AgroMind</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
''' + HTML_GLOBAL_STYLES + '''
    </style>
</head>
<body>
    <div class="app-container">
''' + HEADER_NAV_TEMPLATE + FLASH_MESSAGES_TEMPLATE + '''
        <main class="main-content">
            <div class="auth-card">
                <div class="auth-header">
                    <div class="hero-icon">
                        <i class="fas fa-sign-in-alt"></i>
                    </div>
                    <h1 class="auth-title">Welcome Back</h1>
                    <p class="auth-subtitle">Sign in to your Crop Advisor account</p>
                </div>

                <form method="POST">
                    <div class="form-group">
                        <label class="form-label">
                            <i class="fas fa-user"></i>
                            Username
                        </label>
                            <input type="text" class="form-input" name="username" placeholder="Enter your username" required>
                    </div>

                    <div class="form-group">
                        <label class="form-label">
                            <i class="fas fa-lock"></i>
                            Password
                        </label>
                        <input type="password" class="form-input" name="password" placeholder="Enter your password" required>
                    </div>

                    <button type="submit" class="submit-btn">
                        <i class="fas fa-door-open"></i>
                        Login
                    </button>
                </form>
                
                <a href="/signup" class="auth-link">Don't have an account? Sign Up</a>
            </div>
        </main>

        <footer class="footer">
            <div class="footer-content">
                <p>&copy; 2024 AgroMind Crop Advisor.</p>
            </div>
        </footer>
    </div>
</body>
</html>
'''

SIGNUP_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sign Up - AgroMind</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
''' + HTML_GLOBAL_STYLES + '''
    </style>
</head>
<body>
    <div class="app-container">
''' + HEADER_NAV_TEMPLATE + FLASH_MESSAGES_TEMPLATE + '''
        <main class="main-content">
            <div class="auth-card">
                <div class="auth-header">
                    <div class="hero-icon">
                        <i class="fas fa-user-plus"></i>
                    </div>
                    <h1 class="auth-title">Create Account</h1>
                    <p class="auth-subtitle">Join the Crop Advisor community</p>
                </div>

                <form method="POST">
                    <div class="form-group">
                        <label class="form-label">
                            <i class="fas fa-user"></i>
                            Username
                        </label>
                        <input type="text" class="form-input" name="username" placeholder="Choose a username" required>
                    </div>

                    <div class="form-group">
                        <label class="form-label">
                            <i class="fas fa-lock"></i>
                            Password
                        </label>
                        <input type="password" class="form-input" name="password" placeholder="Choose a secure password" required>
                    </div>

                    <button type="submit" class="submit-btn">
                        <i class="fas fa-seedling"></i>
                        Sign Up as Normal User
                    </button>
                </form>
                
                <a href="/login" class="auth-link">Already have an account? Login</a>
            </div>
        </main>

        <footer class="footer">
            <div class="footer-content">
                <p>&copy; 2024 AgroMind Crop Advisor.</p>
            </div>
        </footer>
    </div>
</body>
</html>
'''

ADD_CROP_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% if crop %}Edit Crop{% else %}Admin - Add Crop{% endif %} - AgroMind</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
''' + HTML_GLOBAL_STYLES + '''
        /* Admin specific layout tweaks */
        .main-content {
            padding: 2rem 0;
            background: none;
        }
        .admin-header {
            text-align: center;
            margin-bottom: 2.5rem;
            color: var(--primary-dark);
            border-bottom: 2px solid var(--border);
            padding-bottom: 1.5rem;
        }
        .admin-title {
            font-size: 2.2rem;
            font-weight: 700;
        }
        .admin-subtitle {
            color: var(--text-light);
            font-size: 1.1rem;
            margin-top: 0.5rem;
        }
    </style>
</head>
<body>
    <div class="app-container">
''' + HEADER_NAV_TEMPLATE + FLASH_MESSAGES_TEMPLATE + '''
        <main class="main-content">
            <div class="container">
                <div class="admin-card">
                    <div class="admin-header">
                        <i class="fas fa-seedling" style="font-size: 3rem; color: var(--secondary);"></i>
                        <h1 class="admin-title">{% if crop %}Edit Crop: {{ crop.crop_name }}{% else %}Add New Crop{% endif %}</h1>
                        <p class="admin-subtitle">{% if crop %}Update the details for the selected crop.{% else %}Populate the crop database for farmer recommendations.{% endif %}</p>
                    </div>

                    <form method="POST">
                        <div class="form-grid">
                            <div class="form-group">
                                <label class="form-label"><i class="fas fa-tag"></i> Crop Name</label>
                                <input type="text" class="form-input" name="crop_name" value="{% if crop %}{{ crop.crop_name }}{% endif %}" required>
                            </div>

                            <div class="form-group">
                                <label class="form-label"><i class="fas fa-layer-group"></i> Crop Type (e.g., Cereal, Pulse, Fruit)</label>
                                <input type="text" class="form-input" name="crop_type" value="{% if crop %}{{ crop.crop_type }}{% endif %}" required>
                            </div>

                            <div class="form-group">
                                <label class="form-label"><i class="fas fa-mountain"></i> Required Soil Type</label>
                                <input type="text" class="form-input" name="required_soil_type" placeholder="e.g., Loamy, Sandy Loam" value="{% if crop %}{{ crop.required_soil_type }}{% endif %}" required>
                            </div>

                            <div class="form-group">
                                <label class="form-label"><i class="fas fa-cloud-sun"></i> Required Climate Region</label>
                                <select class="form-select" name="required_climate_region" required>
                                    {% set selected_climate = crop.required_climate_region if crop else '' %}
                                    <option value="Temperate" {% if selected_climate == 'Temperate' %}selected{% endif %}>Temperate</option>
                                    <option value="Tropical" {% if selected_climate == 'Tropical' %}selected{% endif %}>Tropical</option>
                                    <option value="Subtropical" {% if selected_climate == 'Subtropical' %}selected{% endif %}>Subtropical</option>
                                </select>
                            </div>

                            <div class="form-group">
                                <label class="form-label"><i class="fas fa-tint"></i> Water Requirement</label>
                                <select class="form-select" name="water_requirement" required>
                                    {% set selected_water = crop.water_requirement if crop else '' %}
                                    <option value="High" {% if selected_water == 'High' %}selected{% endif %}>High</option>
                                    <option value="Medium" {% if selected_water == 'Medium' %}selected{% endif %}>Medium</option>
                                    <option value="Low" {% if selected_water == 'Low' %}selected{% endif %}>Low</option>
                                </select>
                            </div>
                            
                            <div class="form-group">
                                <label class="form-label"><i class="fas fa-calendar-day"></i> Maturity Days</label>
                                <input type="number" class="form-input" name="maturity_days" min="1" value="{% if crop %}{{ crop.maturity_days }}{% endif %}" required>
                            </div>

                            <div class="form-group full-width">
                                <label class="form-label"><i class="fas fa-info-circle"></i> Crop Info/Description</label>
                                <textarea type="text" class="form-textarea" name="crop_info" rows="3" required>{% if crop %}{{ crop.crop_info }}{% endif %}</textarea>
                            </div>
                        </div>

                        <div class="steps-group">
                            <h3><i class="fas fa-list-ol"></i> 6-Step Growing Guide</h3>
                            <div class="form-grid">
                                <div class="form-group"><label class="form-label">Step 1 (Preparation)</label><input type="text" class="form-input" name="step_1" value="{% if crop %}{{ crop.step_1 }}{% endif %}" required></div>
                                <div class="form-group"><label class="form-label">Step 2 (Planting)</label><input type="text" class="form-input" name="step_2" value="{% if crop %}{{ crop.step_2 }}{% endif %}"></div>
                                <div class="form-group"><label class="form-label">Step 3 (Early Care)</label><input type="text" class="form-input" name="step_3" value="{% if crop %}{{ crop.step_3 }}{% endif %}"></div>
                                <div class="form-group"><label class="form-label">Step 4 (Nutrient/Water)</label><input type="text" class="form-input" name="step_4" value="{% if crop %}{{ crop.step_4 }}{% endif %}"></div>
                                <div class="form-group"><label class="form-label">Step 5 (Pest/Disease)</label><input type="text" class="form-input" name="step_5" value="{% if crop %}{{ crop.step_5 }}{% endif %}"></div>
                                <div class="form-group"><label class="form-label">Step 6 (Harvest)</label><input type="text" class="form-input" name="step_6" value="{% if crop %}{{ crop.step_6 }}{% endif %}"></div>
                            </div>
                        </div>

                        <button type="submit" class="submit-btn">
                            <i class="fas fa-database"></i>
                            {% if crop %}Update Crop{% else %}Save Crop to Database{% endif %}
                        </button>
                        
                    </form>
                </div>
            </div>
        </main>

        <footer class="footer">
            <div class="footer-content">
                <p>&copy; 2024 AgroMind Crop Advisor. Professional agricultural guidance for modern farming.</p>
            </div>
        </footer>
    </div>
</body>
</html>
'''

# ----------------------------------------------------------------------
# --- Flask Routes ---
# ----------------------------------------------------------------------

@app.route('/', methods=['GET', 'POST'])
@login_required # Mandates login for the main form
def index():
    """Handles the input form submission and renders the form."""
    if request.method == 'POST':
        try:
            soil_type = request.form['soil_type']
            land_size = float(request.form['land_size'])
            climate_region = request.form['climate_region']
            water_availability = request.form['water_availability']
        except (ValueError, KeyError) as e:
            return f"Error: Invalid form data - {str(e)}", 400

        suggested_crops = suggest_crops_flexible(soil_type, climate_region, water_availability)
        best_crop_name = suggested_crops[0]['crop_name'] if suggested_crops else 'No suitable crop found'

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO farmers_data 
                (soil_type, land_size, climate_region, water_availability, suggested_crop)
                VALUES (%s, %s, %s, %s, %s)
            ''', (soil_type, land_size, climate_region, water_availability, best_crop_name))
            new_entry_id = cursor.lastrowid
            conn.commit()
        except mysql.connector.Error as e:
            conn.rollback()
            return f"Database error: {str(e)}", 500
        finally:
            cursor.close()
            conn.close()

        return redirect(url_for('results', entry_id=new_entry_id))

    return render_template_string(INPUT_FORM_HTML) 

@app.route('/results/<int:entry_id>')
@login_required # Mandates login for viewing results
def results(entry_id):
    """Displays the suggested crops and steps based on the farmer's ID."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute('SELECT * FROM farmers_data WHERE id = %s', (entry_id,))
        farmer_entry = cursor.fetchone()
        crops_data = []
        if farmer_entry:
            crops_data = suggest_crops_flexible(
                farmer_entry['soil_type'], 
                farmer_entry['climate_region'], 
                farmer_entry['water_availability']
            )
    except mysql.connector.Error as e:
        return f"Database error: {str(e)}", 500
    finally:
        cursor.close()
        conn.close()
    
    if farmer_entry is None:
        return "Entry not found in the database.", 404
        
    return render_template_string(RESULTS_HTML, farmer=farmer_entry, crops=crops_data)

@app.route('/all-crops')
@login_required # Mandates login to view the database
def all_crops():
    """Show all available crops in the database."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM crop_suggestions ORDER BY crop_type, crop_name')
    crops = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template_string(ALL_CROPS_HTML, crops=crops)

@app.route('/popular')
def popular_crops():
    """Show popular crops - redirects to all crops for now."""
    return redirect('/all-crops')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, username, password_hash, role FROM users WHERE username = %s", (username,))
        user_data = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user_data and check_password_hash(user_data['password_hash'], password):
            user = User(user_data['id'], user_data['username'], user_data['role'])
            login_user(user)
            flash(f'Logged in successfully as {user.username} ({user.role})!', 'success')
            
            if user.role == 'Admin':
                return redirect(url_for('add_crop'))
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
            
    return render_template_string(LOGIN_HTML)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return redirect(url_for('signup'))
            
        password_hash = generate_password_hash(password)
        role = 'Normal'
        
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)",
                (username, password_hash, role)
            )
            conn.commit()
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
        except mysql.connector.IntegrityError:
            flash(f'Username "{username}" already exists. Choose a different one.', 'danger')
        except mysql.connector.Error as e:
            flash(f'An error occurred: {e}', 'danger')
        finally:
            cursor.close()
            conn.close()

    return render_template_string(SIGNUP_HTML)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/admin/add-crop', methods=['GET', 'POST'])
@login_required
def add_crop():
    """Admin route to add a new crop."""
    if current_user.role != 'Admin':
        flash('Access denied. Only administrators can add new crops.', 'danger')
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        try:
            data = (
                request.form['crop_name'],
                request.form['required_soil_type'],
                request.form['required_climate_region'],
                request.form['water_requirement'],
                request.form.get('step_1'),
                request.form.get('step_2'),
                request.form.get('step_3'),
                request.form.get('step_4'),
                request.form.get('step_5'),
                request.form.get('step_6'),
                request.form['crop_info'],
                request.form['crop_type'],
                int(request.form['maturity_days'])
            )
            
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO crop_suggestions 
                (crop_name, required_soil_type, required_climate_region, water_requirement, 
                 step_1, step_2, step_3, step_4, step_5, step_6, crop_info, crop_type, maturity_days)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', data)
            conn.commit()
            flash(f"Crop '{request.form['crop_name']}' successfully added!", 'success')
            return redirect(url_for('all_crops'))
        except mysql.connector.IntegrityError:
            flash(f"Crop '{request.form['crop_name']}' already exists. Cannot add duplicate crop name.", 'danger')
        except (ValueError, KeyError) as e:
            flash(f"Invalid form data: {str(e)}. Please check all required fields.", 'danger')
        except mysql.connector.Error as e:
            flash(f"Database error: {str(e)}", 'danger')
        finally:
            cursor.close()
            conn.close()

    return render_template_string(ADD_CROP_HTML, crop=None) # Passing crop=None for the Add form

@app.route('/admin/edit-crop/<int:crop_id>', methods=['GET', 'POST'])
@login_required
def edit_crop(crop_id):
    """Admin route to edit an existing crop."""
    if current_user.role != 'Admin':
        flash('Access denied. Only administrators can edit crops.', 'danger')
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        try:
            data = (
                request.form['crop_name'],
                request.form['required_soil_type'],
                request.form['required_climate_region'],
                request.form['water_requirement'],
                request.form.get('step_1'),
                request.form.get('step_2'),
                request.form.get('step_3'),
                request.form.get('step_4'),
                request.form.get('step_5'),
                request.form.get('step_6'),
                request.form['crop_info'],
                request.form['crop_type'],
                int(request.form['maturity_days']),
                crop_id # The ID is the last parameter for the WHERE clause
            )
            
            cursor.execute('''
                UPDATE crop_suggestions 
                SET crop_name=%s, required_soil_type=%s, required_climate_region=%s, water_requirement=%s, 
                    step_1=%s, step_2=%s, step_3=%s, step_4=%s, step_5=%s, step_6=%s, crop_info=%s, 
                    crop_type=%s, maturity_days=%s
                WHERE crop_id=%s
            ''', data)
            conn.commit()
            flash(f"Crop '{request.form['crop_name']}' updated successfully!", 'success')
            return redirect(url_for('all_crops'))
        except mysql.connector.Error as e:
            flash(f"Database error during update: {str(e)}", 'danger')
            conn.rollback()
        except (ValueError, KeyError) as e:
            flash(f"Invalid form data: {str(e)}. Please check all required fields.", 'danger')
        finally:
            cursor.close()
            conn.close()
            
    # GET request: Show pre-populated form
    try:
        cursor.execute('SELECT * FROM crop_suggestions WHERE crop_id = %s', (crop_id,))
        crop_data = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()
    
    if crop_data is None:
        flash("Crop not found.", 'danger')
        return redirect(url_for('all_crops'))
        
    return render_template_string(ADD_CROP_HTML, crop=crop_data)


# ----------------------------------------------------------------------
# --- Run Application ---
# ----------------------------------------------------------------------

if __name__ == '__main__':
    print(f"🚀 Starting AgroMind Professional Crop Advisor...")
    print(f"🔑 Default Admin: username='admin', password='adminpass'")
    print(f"🔒 All recommendation features now require user login.")
    print(f"✏️ Admin can now edit existing crops via the /all-crops page.")
    print(f"🌐 Application running on: http://127.0.0.1:5000/")
    app.run(host='127.0.0.1', port=5000)