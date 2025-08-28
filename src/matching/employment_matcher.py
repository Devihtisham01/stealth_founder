# src/matching/employment_matcher.py
import sys
import os
import json
import re
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from collections import defaultdict, Counter
from difflib import SequenceMatcher
import logging

# Setup project path
current_file = os.path.abspath(__file__)
project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_file)))
sys.path.insert(0, project_root)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class MatchResult:
    """Structured match result with all scoring details"""
    founder_id: str
    startup_id: str
    confidence_score: float
    confidence_tier: str
    founder_data: Dict[str, Any]
    startup_data: Dict[str, Any]
    match_reasons: List[str]
    risk_factors: List[str]
    scoring_breakdown: Dict[str, float]

class CompanyNameNormalizer:
    """Handle company name variations and normalization"""
    
    LEGAL_SUFFIXES = [
        'inc', 'corp', 'corporation', 'company', 'co', 'llc', 'ltd', 'limited', 
        'pbc', 'public benefit corporation', 'llp', 'lp', 'partnership'
    ]
    
    COMMON_REPLACEMENTS = {
        '&': 'and',
        '+': 'plus',
        '@': 'at'
    }
    
    @classmethod
    def normalize(cls, company_name: str) -> str:
        """Normalize company name for matching"""
        if not company_name or not isinstance(company_name, str):
            return ""
        
        # Convert to lowercase and strip
        normalized = company_name.lower().strip()
        
        # Remove common punctuation
        normalized = re.sub(r'[.,!?;:]', '', normalized)
        
        # Handle common replacements
        for old, new in cls.COMMON_REPLACEMENTS.items():
            normalized = normalized.replace(old, new)
        
        # Remove legal suffixes
        words = normalized.split()
        filtered_words = []
        
        for word in words:
            if word not in cls.LEGAL_SUFFIXES:
                filtered_words.append(word)
        
        return ' '.join(filtered_words).strip()
    
    @classmethod
    def similarity_score(cls, name1: str, name2: str) -> float:
        """Calculate similarity between normalized company names"""
        norm1 = cls.normalize(name1)
        norm2 = cls.normalize(name2)
        
        if not norm1 or not norm2:
            return 0.0
        
        # Exact match after normalization
        if norm1 == norm2:
            return 1.0
        
        # Sequence similarity
        seq_sim = SequenceMatcher(None, norm1, norm2).ratio()
        
        # Word overlap for different orderings
        words1 = set(norm1.split())
        words2 = set(norm2.split())
        
        if words1 and words2:
            overlap = len(words1.intersection(words2)) / len(words1.union(words2))
        else:
            overlap = 0.0
        
        return max(seq_sim, overlap)

class DataValidator:
    """Validate and clean input data"""
    
    @staticmethod
    def validate_founder_data(founder: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate founder data quality"""
        errors = []
        
        # Required fields
        required_fields = ['pdl_id', 'full_name', 'last_big_tech_departure_date']
        for field in required_fields:
            if not founder.get(field):
                errors.append(f"Missing required field: {field}")
        
        # Validate departure data
        departure = founder.get('last_big_tech_departure_date')
        if departure and isinstance(departure, dict):
            if not departure.get('company'):
                errors.append("Missing departure company")
            if not departure.get('departure_date'):
                errors.append("Missing departure date")
        
        # Validate current company
        current_company = founder.get('current_company')
        if current_company and not current_company.get('name'):
            errors.append("Current company missing name")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_startup_data(startup: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate startup data quality"""
        errors = []
        
        # Required fields
        required_fields = ['id', 'name', 'founded']
        for field in required_fields:
            if not startup.get(field):
                errors.append(f"Missing required field: {field}")
        
        # Validate founding year
        founded = startup.get('founded')
        if founded and not isinstance(founded, (int, float)):
            errors.append("Founded year should be numeric")
        elif founded and (founded < 2015 or founded > 2025):
            errors.append(f"Suspicious founding year: {founded}")
        
        return len(errors) == 0, errors

class EmploymentMatcher:
    """Core matching logic with statistical rigor"""
    
    def __init__(self, 
                 min_company_similarity: float = 0.85,
                 high_confidence_threshold: float = 85.0,
                 manual_review_threshold: float = 70.0):
        
        self.min_company_similarity = min_company_similarity
        self.high_confidence_threshold = high_confidence_threshold
        self.manual_review_threshold = manual_review_threshold
        
        # Statistics tracking
        self.stats = {
            'founders_processed': 0,
            'startups_processed': 0,
            'employment_matches_found': 0,
            'high_confidence_matches': 0,
            'manual_review_matches': 0,
            'data_quality_issues': 0
        }
        
        self.normalizer = CompanyNameNormalizer()
        self.validator = DataValidator()
    
    def calculate_timing_score(self, departure_date: str, founding_year: int, employment_start: Optional[str] = None) -> Tuple[float, str]:
        """Calculate timing alignment score with detailed reasoning"""
        
        try:
            # Parse departure date (YYYY-MM format)
            departure_year = int(departure_date.split('-')[0])
            departure_month = int(departure_date.split('-')[1]) if '-' in departure_date else 6
            
            # Calculate months between departure and founding
            months_diff = (founding_year - departure_year) * 12 - departure_month + 6  # Assume mid-year founding
            
            if months_diff < 0:
                return 0.0, f"Founded before departure ({abs(months_diff)} months early)"
            elif months_diff <= 6:
                return 20.0, f"Perfect timing ({months_diff} months after departure)"
            elif months_diff <= 12:
                return 15.0, f"Good timing ({months_diff} months after departure)"
            elif months_diff <= 18:
                return 10.0, f"Reasonable timing ({months_diff} months after departure)"
            elif months_diff <= 24:
                return 5.0, f"Late timing ({months_diff} months after departure)"
            else:
                return 0.0, f"Too late ({months_diff} months after departure)"
                
        except (ValueError, IndexError) as e:
            logger.warning(f"Error parsing dates: {departure_date}, {founding_year} - {e}")
            return 0.0, "Could not parse timing data"
    
    def calculate_role_seniority_score(self, current_role: Dict[str, Any], startup_size: str) -> Tuple[float, str]:
        """Calculate likelihood of being founder based on role and company size"""
        
        title = (current_role.get('title') or '').lower()
        role = (current_role.get('role') or '').lower()
        levels = [str(level).lower() for level in current_role.get('levels', [])]
        
        # Founder/leadership titles
        founder_keywords = ['founder', 'co-founder', 'ceo', 'cto', 'cfo', 'president', 'principal', 'chief']
        if any(keyword in title for keyword in founder_keywords):
            return 25.0, f"Leadership title: {current_role.get('title')}"
        
        # Director+ at small company
        if any(level in ['director', 'vp', 'head'] for level in levels):
            if startup_size in ['1-10', '11-50']:
                return 20.0, f"Senior role at small company: {current_role.get('title')}"
            else:
                return 15.0, f"Senior role: {current_role.get('title')}"
        
        # Technical leadership
        tech_leadership = ['lead', 'principal', 'staff', 'senior']
        if any(level in tech_leadership for level in levels) and role in ['engineering', 'product', 'research']:
            if startup_size in ['1-10']:
                return 15.0, f"Senior technical role at startup: {current_role.get('title')}"
            else:
                return 10.0, f"Senior technical role: {current_role.get('title')}"
        
        # Regular employee
        return 5.0, f"Standard role: {current_role.get('title')}"
    
    def calculate_industry_alignment_score(self, founder_departure: Dict[str, Any], startup_industry: str) -> Tuple[float, str]:
        """Calculate industry/skill alignment score"""
        
        departure_role = (founder_departure.get('role') or '').lower()
        departure_sub_role = (founder_departure.get('sub_role') or '').lower()
        startup_industry_lower = (startup_industry or '').lower()
        
        # Perfect alignment
        ai_roles = ['research', 'data_science', 'data_engineering', 'scientific']
        ai_industries = ['computer software', 'artificial intelligence', 'machine learning', 'internet']
        
        if departure_role in ai_roles or departure_sub_role in ['data_science', 'data_engineering']:
            if any(ai_ind in startup_industry_lower for ai_ind in ai_industries):
                return 15.0, f"Perfect AI/ML alignment: {departure_role} → {startup_industry}"
        
        # Good alignment
        tech_roles = ['engineering', 'product']
        tech_industries = ['computer software', 'internet', 'information technology']
        
        if departure_role in tech_roles:
            if any(tech_ind in startup_industry_lower for tech_ind in tech_industries):
                return 10.0, f"Good tech alignment: {departure_role} → {startup_industry}"
        
        # Business alignment
        business_roles = ['sales', 'marketing', 'operations']
        if departure_role in business_roles:
            return 5.0, f"Business role relevance: {departure_role}"
        
        return 0.0, f"No clear alignment: {departure_role} → {startup_industry}"
    
    def find_employment_matches(self, founders: List[Dict[str, Any]], startups: List[Dict[str, Any]]) -> List[MatchResult]:
        """Find employment-based matches between founders and startups"""
        
        logger.info(f"Starting employment matching: {len(founders)} founders × {len(startups)} startups")
        
        matches = []
        valid_founders = []
        valid_startups = []
        
        # Validate input data
        for founder in founders:
            is_valid, errors = self.validator.validate_founder_data(founder)
            if is_valid:
                valid_founders.append(founder)
            else:
                self.stats['data_quality_issues'] += 1
                logger.warning(f"Invalid founder data {founder.get('pdl_id', 'unknown')}: {errors}")
        
        for startup in startups:
            is_valid, errors = self.validator.validate_startup_data(startup)
            if is_valid:
                valid_startups.append(startup)
            else:
                self.stats['data_quality_issues'] += 1
                logger.warning(f"Invalid startup data {startup.get('id', 'unknown')}: {errors}")
        
        logger.info(f"After validation: {len(valid_founders)} founders, {len(valid_startups)} startups")
        
        # Build startup name lookup for efficient matching
        startup_lookup = {}
        for startup in valid_startups:
            normalized_name = self.normalizer.normalize(startup['name'])
            if normalized_name:
                startup_lookup[normalized_name] = startup
        
        logger.info(f"Built startup lookup with {len(startup_lookup)} normalized names")
        
        # Process each founder
        for founder in valid_founders:
            self.stats['founders_processed'] += 1
            
            current_company = founder.get('current_company')
            if not current_company:
                logger.info(f"Founder {founder.get('full_name')} has no current_company")
                continue
            if not current_company.get('name'):
                logger.info(f"Founder {founder.get('full_name')} current_company has no name: {current_company}")
                continue
            
            logger.info(f"Processing founder {founder.get('full_name')} at {current_company['name']}")
            
            current_company_name = current_company['name']
            
            # Find matching startups by company name
            best_match = None
            best_similarity = 0.0
            
            for startup_norm_name, startup in startup_lookup.items():
                similarity = self.normalizer.similarity_score(current_company_name, startup['name'])
                
                if similarity >= self.min_company_similarity and similarity > best_similarity:
                    best_similarity = similarity
                    best_match = startup
            
            if best_match:
                self.stats['employment_matches_found'] += 1
                
                # Calculate confidence score
                match_result = self._score_match(founder, best_match, best_similarity)
                matches.append(match_result)
                
                if match_result.confidence_score >= self.high_confidence_threshold:
                    self.stats['high_confidence_matches'] += 1
                elif match_result.confidence_score >= self.manual_review_threshold:
                    self.stats['manual_review_matches'] += 1
        
        # Sort by confidence score
        matches.sort(key=lambda x: x.confidence_score, reverse=True)
        
        logger.info(f"Matching complete. Found {len(matches)} total matches")
        self._log_statistics()
        
        return matches
    
    def _score_match(self, founder: Dict[str, Any], startup: Dict[str, Any], name_similarity: float) -> MatchResult:
        """Score a founder-startup employment match"""
        
        scoring_breakdown = {}
        match_reasons = []
        risk_factors = []
        
        # Base score for employment connection
        total_score = 30.0
        scoring_breakdown['employment_connection'] = 30.0
        match_reasons.append(f"Employment connection (name similarity: {name_similarity:.1%})")
        
        # Company name similarity bonus
        if name_similarity >= 0.95:
            bonus = 20.0
            match_reasons.append("Excellent company name match")
        elif name_similarity >= 0.90:
            bonus = 15.0
            match_reasons.append("Strong company name match")
        else:
            bonus = 10.0
            risk_factors.append(f"Company name similarity only {name_similarity:.1%}")
        
        total_score += bonus
        scoring_breakdown['name_similarity'] = bonus
        
        # Timing score
        departure = founder.get('last_big_tech_departure_date', {})
        if departure.get('departure_date') and startup.get('founded'):
            timing_score, timing_reason = self.calculate_timing_score(
                departure['departure_date'], 
                startup['founded']
            )
            total_score += timing_score
            scoring_breakdown['timing'] = timing_score
            match_reasons.append(timing_reason)
        
        # Role seniority score
        current_role = founder.get('current_company', {})
        if current_role:
            role_score, role_reason = self.calculate_role_seniority_score(
                current_role, 
                startup.get('size', '')
            )
            total_score += role_score
            scoring_breakdown['role_seniority'] = role_score
            match_reasons.append(role_reason)
        
        # Industry alignment score
        if departure and startup.get('industry'):
            industry_score, industry_reason = self.calculate_industry_alignment_score(
                departure, 
                startup['industry']
            )
            total_score += industry_score
            scoring_breakdown['industry_alignment'] = industry_score
            match_reasons.append(industry_reason)
        
        # Determine confidence tier
        if total_score >= self.high_confidence_threshold:
            confidence_tier = "high_confidence"
        elif total_score >= self.manual_review_threshold:
            confidence_tier = "manual_review"
        else:
            confidence_tier = "low_confidence"
        
        return MatchResult(
            founder_id=founder['pdl_id'],
            startup_id=startup['id'],
            confidence_score=round(total_score, 1),
            confidence_tier=confidence_tier,
            founder_data={
                'pdl_id': founder['pdl_id'],
                'full_name': founder.get('full_name'),
                'last_big_tech_departure_date': departure,
                'current_company': founder.get('current_company', {})
            },
            startup_data={
                'id': startup['id'], 
                'name': startup['name'],
                'founded': startup.get('founded'),
                'industry': startup.get('industry'),
                'size': startup.get('size')
            },
            match_reasons=match_reasons,
            risk_factors=risk_factors,
            scoring_breakdown=scoring_breakdown
        )
    
    def _log_statistics(self):
        """Log comprehensive matching statistics"""
        logger.info("=== MATCHING STATISTICS ===")
        logger.info(f"Founders processed: {self.stats['founders_processed']}")
        logger.info(f"Startups processed: {self.stats['startups_processed']}")
        logger.info(f"Employment matches found: {self.stats['employment_matches_found']}")
        logger.info(f"High confidence matches: {self.stats['high_confidence_matches']}")
        logger.info(f"Manual review matches: {self.stats['manual_review_matches']}")
        logger.info(f"Data quality issues: {self.stats['data_quality_issues']}")
        
        if self.stats['founders_processed'] > 0:
            match_rate = (self.stats['employment_matches_found'] / self.stats['founders_processed']) * 100
            logger.info(f"Overall match rate: {match_rate:.1f}%")

def save_matches_to_jsonl(matches: List[MatchResult], output_file: str):
    """Save matches to JSONL format with proper error handling"""
    
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        for match in matches:
            match_dict = {
                'match_id': f"{match.founder_id}_{match.startup_id}",
                'confidence_tier': match.confidence_tier,
                'confidence_score': match.confidence_score,
                'founder': match.founder_data,
                'startup': match.startup_data,
                'match_reasons': match.match_reasons,
                'risk_factors': match.risk_factors,
                'scoring_breakdown': match.scoring_breakdown,
                'company_name_similarity': match.scoring_breakdown.get('name_similarity', 0) / 20.0  # Normalize to 0-1
            }
            
            f.write(json.dumps(match_dict, ensure_ascii=False) + '\n')

def main():
    """Main execution function"""
    
    print("=== EMPLOYMENT-BASED FOUNDER-STARTUP MATCHING ===")
    
    # Input files
    FOUNDERS_FILE = 'data/processed/potential_founders.json'
    STARTUPS_FILE = 'data/processed/qualified_startups.json' 
    
    # Output files
    OUTPUT_DIR = 'data/results'
    ALL_MATCHES_FILE = f'{OUTPUT_DIR}/employment_matches.jsonl'
    HIGH_CONFIDENCE_FILE = f'{OUTPUT_DIR}/high_confidence_employment_matches.jsonl'
    MANUAL_REVIEW_FILE = f'{OUTPUT_DIR}/manual_review_employment_matches.jsonl'
    
    # Validate input files exist
    for file_path in [FOUNDERS_FILE, STARTUPS_FILE]:
        if not os.path.exists(file_path):
            logger.error(f"Input file not found: {file_path}")
            return
    
    # Load data
    logger.info("Loading qualified founders...")
    with open(FOUNDERS_FILE, 'r', encoding='utf-8') as f:
        founders = json.load(f)
    logger.info(f"Loaded {len(founders)} qualified founders")
    
    logger.info("Loading qualified startups...")
    with open(STARTUPS_FILE, 'r', encoding='utf-8') as f:
        startups = json.load(f)
    logger.info(f"Loaded {len(startups)} qualified startups")
    
    # Initialize matcher
    matcher = EmploymentMatcher(
        min_company_similarity=0.5,
        high_confidence_threshold=80.0,
        manual_review_threshold=60.0
    )
    
    # Perform matching
    matches = matcher.find_employment_matches(founders, startups)
    
    # Separate by confidence tiers
    high_confidence = [m for m in matches if m.confidence_tier == 'high_confidence']
    manual_review = [m for m in matches if m.confidence_tier == 'manual_review']
    
    # Save results
    logger.info("Saving results...")
    save_matches_to_jsonl(matches, ALL_MATCHES_FILE)
    save_matches_to_jsonl(high_confidence, HIGH_CONFIDENCE_FILE)
    save_matches_to_jsonl(manual_review, MANUAL_REVIEW_FILE)
    
    # Final summary
    print(f"\n=== RESULTS SUMMARY ===")
    print(f"Total matches found: {len(matches)}")
    print(f"High confidence matches (≥85): {len(high_confidence)}")
    print(f"Manual review matches (70-84): {len(manual_review)}")
    print(f"Results saved to: {OUTPUT_DIR}")
    
    # Show top matches
    if high_confidence:
        print(f"\nTop 5 High Confidence Matches:")
        for i, match in enumerate(high_confidence[:5], 1):
            founder_name = match.founder_data.get('full_name', 'Unknown')
            startup_name = match.startup_data.get('name', 'Unknown')
            print(f"{i}. {founder_name} → {startup_name} (Score: {match.confidence_score})")
            print(f"   Reasons: {', '.join(match.match_reasons[:2])}")
    
    return matches

if __name__ == "__main__":
    matches = main()