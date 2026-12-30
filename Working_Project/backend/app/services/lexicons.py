"""Hand-written vocabularies used by the NLP stage. Patterns are regular expressions matched on lower-cased text."""

SEGMENTS = {
    # name: (pattern, type, typical needs - general guidance, not measured data)
    "Students": (r"\b(students?|learners?|undergraduates?|college|campus)\b", "B2C", ["Low cost", "Mobile-first access", "Visible progress"]),
    "Teachers & schools": (r"\b(teachers?|schools?|educators?|universit\w+|tutors?|k-?12)\b", "B2B", ["Easy classroom roll-out", "Curriculum fit", "Admin reporting"]),
    "Parents & families": (r"\b(parents?|famil(y|ies)|kids?|children|moms?|dads?)\b", "B2C", ["Trust and safety", "Convenience", "Clear value"]),
    "Patients": (r"\b(patients?|chronic|caregivers?|elderly|seniors?)\b", "B2C", ["Privacy", "Clinical reliability", "Simple experience"]),
    "Doctors & clinics": (r"\b(doctors?|clinics?|hospitals?|physicians?|clinicians?|nurses?|providers?|health systems?)\b", "B2B", ["Workflow integration", "Regulatory compliance", "Time savings"]),
    "Farmers": (r"\b(farm(ers?|s|ing)?|growers?|agricultur\w+|agri\w*|crops?)\b", "B2B", ["Local-language support", "Low upfront cost", "Works on poor connectivity"]),
    "Small businesses": (r"\b(small (and medium |& medium )?business(es)?|smbs?|smes?|msmes?|merchants?|shop ?owners?|local business(es)?|kirana)\b", "B2B", ["Fast set-up", "Affordable plans", "Time savings"]),
    "Enterprises": (r"\b(enterprises?|large (companies|organi[sz]ations)|corporat\w+|fortune 500)\b", "B2B", ["Security and compliance", "Integrations", "Measurable return"]),
    "Startups & founders": (r"\b(startups?|founders?|entrepreneurs?|early[- ]stage)\b", "B2B", ["Speed", "Flexible pricing", "Guidance"]),
    "Developers": (r"\b(developers?|engineers?|programmers?|software teams?|devops)\b", "B2B", ["Good documentation", "APIs", "Reliability"]),
    "Freelancers & creators": (r"\b(freelancers?|creators?|influencers?|artists?|gig workers?|contractors?)\b", "B2C", ["Steady income", "Simple payments", "Audience growth"]),
    "Restaurants & food outlets": (r"\b(restaurants?|cafes?|kitchens?|food outlets?|canteens?)\b", "B2B", ["Lower waste", "Thin-margin pricing", "Quick staff training"]),
    "Retailers & online sellers": (r"\b(retail(ers?)?|e-?commerce|online (stores?|sellers?|brands?)|d2c|brands?)\b", "B2B", ["Higher conversion", "Inventory accuracy", "Marketing return"]),
    "Finance teams": (r"\b(cfos?|finance teams?|accountants?|accounting|bookkeep\w+|controllers?)\b", "B2B", ["Accuracy", "Audit trail", "Integrations with accounting tools"]),
    "Banks & lenders": (r"\b(banks?|lenders?|financial institutions?|credit unions?|insurers?|insurance companies)\b", "B2B", ["Compliance", "Risk control", "System integration"]),
    "HR & recruiters": (r"\b(hr|recruiters?|recruit\w*|hiring|talent teams?|employers?)\b", "B2B", ["Better candidate match", "Shorter hiring time", "Fairness"]),
    "Sales & marketing teams": (r"\b(sales (teams?|reps?)|marketers?|marketing teams?|go-to-market|gtm)\b", "B2B", ["Pipeline growth", "CRM integration", "Attribution"]),
    "Manufacturers": (r"\b(manufactur\w+|factor(y|ies)|industrial|plants? operators?)\b", "B2B", ["Less downtime", "Safety", "Fits existing machines"]),
    "Logistics & fleets": (r"\b(logistics|fleets?|shippers?|truck\w*|warehouses?|couriers?|freight|drivers?)\b", "B2B", ["Real-time tracking", "Lower cost per delivery", "Reliability"]),
    "Property & construction": (r"\b(real estate|landlords?|tenants?|property managers?|home ?owners?|builders?|construction|renters?)\b", "B2B", ["Project visibility", "Fewer delays", "Compliance"]),
    "Travellers & commuters": (r"\b(travel(l)?ers?|tourists?|commuters?|passengers?|trips?)\b", "B2C", ["Price transparency", "Safety", "Convenience"]),
    "Fitness & wellness users": (r"\b(fitness|gym|wellness|athletes?|workouts?|weight loss|nutrition|mental health)\b", "B2C", ["Personalisation", "Motivation", "Privacy"]),
    "Gamers": (r"\b(gamers?|players?|esports)\b", "B2C", ["Engagement", "Community", "Low latency"]),
    "Government & NGOs": (r"\b(governments?|ngos?|non-?profits?|municipal\w*|public sector|cities)\b", "B2B", ["Procurement fit", "Transparency", "Long-term support"]),
    "Lawyers & legal teams": (r"\b(lawyers?|law firms?|legal teams?|attorneys?|paralegals?)\b", "B2B", ["Confidentiality", "Accuracy", "Citations"]),
    "Working professionals": (r"\b(professionals?|employees?|remote workers?|office workers?|knowledge workers?)\b", "B2C", ["Time savings", "Works with existing tools", "Privacy"]),
    "General consumers": (r"\b(consumers?|people|users?|individuals?|shoppers?|households?|everyone)\b", "B2C", ["Ease of use", "Fair pricing", "Trust"]),
}

REVENUE_MODELS = {
    "Subscription": r"\b(subscriptions?|subscribe|monthly (plan|fee|price)|per month|a month|/month|annual plan|saas|membership)\b",
    "Commission": r"\b(commissions?|take rate|transaction fees?|booking fee|percent(age)? of (each|every|the) (sale|order|transaction)|% (of|on) (each|every))\b",
    "Freemium": r"\b(freemium|free (tier|plan|version)|premium (plan|features?|version|tier))\b",
    "Advertising": r"\b(advertis\w+|sponsored|ad revenue|ads)\b",
    "Usage-based": r"\b(usage[- ]based|pay[- ]as[- ]you[- ]go|pay[- ]per[- ](use|call|scan)|per api call|per (scan|report|delivery|session))\b",
    "One-time sale": r"\b(one[- ]time|sell (the )?(devices?|products?|kits?|hardware)|unit price|per (unit|device|kit))\b",
    "Licensing": r"\b(licen[cs]\w*|white[- ]label)\b",
}
RECURRING = {"Subscription", "Usage-based", "Freemium", "Licensing"}

TECHNOLOGIES = {
    # name: (pattern, difficulty 0-1 used by the technical-feasibility score)
    "Artificial intelligence": (r"\b(ai|artificial intelligence|machine learning|ml|deep learning|neural|predictive models?)\b", 0.15),
    "Large language models": (r"\b(llms?|gpt|generative ai|gen ai|language models?|chatbots?|ai agents?|copilots?)\b", 0.12),
    "Computer vision": (r"\b(computer vision|image recognition|camera|photos?|image analysis)\b", 0.18),
    "Mobile app": (r"\b(mobile apps?|android|ios|smartphone|app)\b", 0.05),
    "Web platform": (r"\b(web ?(app|site|based|platform)s?|websites?|online platform|platform|portal|dashboard)\b", 0.04),
    "IoT & sensors": (r"\b(iot|sensors?|wearables?|smart (device|meter|home)s?|connected devices?)\b", 0.28),
    "Hardware": (r"\b(hardware|devices?|kits?|electronics|batter(y|ies)|chips?)\b", 0.30),
    "Robotics & drones": (r"\b(robots?|robotics|drones?|autonomous vehicles?|humanoids?)\b", 0.45),
    "Blockchain": (r"\b(blockchain|crypto\w*|web3|smart contracts?|nfts?|stablecoins?)\b", 0.25),
    "Biotech": (r"\b(biotech\w*|genom\w+|drug discovery|therapeutics?|synthetic biology|clinical trials?)\b", 0.55),
    "AR / VR": (r"\b(augmented reality|virtual reality|ar/vr|vr|mixed reality)\b", 0.28),
    "Payments": (r"\b(payments?|upi|wallets?|checkout|billing|invoic\w+)\b", 0.15),
    "Data analytics": (r"\b(analytics|big data|data (platform|pipeline)s?|forecast\w*|insights)\b", 0.10),
    "GPS & maps": (r"\b(gps|location[- ]based|maps?|route optimi[sz]ation|real[- ]time tracking)\b", 0.10),
}

DELIVERY = {
    # model: (pattern, scalability 0-1)
    "Physical product / hardware": (r"\b(hardware|devices?|robots?|drones?|kits?|sensors?|wearables?|manufactur(e|ing) our)\b", 0.45),
    "Marketplace": (r"\b(marketplace|connects? \w+( \w+){0,4} (with|to|and)|matches? \w+ with|aggregator)\b", 0.75),
    "On-ground service": (r"\b(home (visits?|service)|cleaning|delivery service|catering|on-?site|door ?step|cloud kitchen|tiffin|repair service)\b", 0.35),
    "Software": (r"\b(app|software|saas|platform|website|tool|api|dashboard|online|ai|chatbot|portal)\b", 0.90),
}

REGULATED = {
    "Healthcare & medical data": (r"\b(patients?|medical|clinical|diagnos\w+|hospitals?|drug|therap\w+|health records?|prescriptions?|telemedicine)\b", 0.45),
    "Financial services": (r"\b(loans?|lending|credit|banking|insurance|invest(ing|ment)|payments?|wallets?|crypto\w*|stablecoins?|trading)\b", 0.45),
    "Children's data": (r"\b(kids?|children|minors)\b", 0.20),
    "Food safety": (r"\b(food|meals?|kitchens?|restaurants?|tiffin|grocery)\b", 0.15),
    "Aviation & drones": (r"\b(drones?|aircraft|aviation)\b", 0.40),
    "Personal data": (r"\b(personal data|biometric|location data|facial recognition|surveillance)\b", 0.25),
    "Employment": (r"\b(gig workers?|payroll|background checks?)\b", 0.15),
}

CAPITAL = {
    "High": r"\b(hardware|devices?|robots?|robotics|drones?|factor(y|ies)|biotech\w*|manufactur(e|ing) our|electric vehicles?|satellites?|warehouses?)\b",
    "Medium": r"\b(delivery|inventory|kitchens?|fleets?|logistics|sensors?|iot|stores?|clinics?|grocery|on-?site)\b",
}

PROBLEM_CUE = r"\b(problem|struggl\w*|difficult\w*|lack\w*|waste\w*|wasting|expensive|time[- ]consuming|manual(ly)?|hard to|unable to|cannot|can't|don't have|do not have|no easy way|suffer\w*|frustrat\w*|inefficien\w*|lose|losing|shortage|delays?|unreliable|fragmented|error-prone|challenge\w*|pain)\b"
SOLUTION_CUE = r"\b((i|we) (want|plan|would like|intend) to|my idea is|(we|i) (are building|build|offer|provide|help|will|plan|want|use|make|let)|our (app|platform|product|solution|tool|system|service|software)|(an?|the) (\w+[- ]){0,5}(app|platform|tool|marketplace|service|system|software|device|website|solution|assistant|chatbot) (that|which|to|for)|enables?|allows?|automat\w+)\b"
USP_CUE = r"\b(unlike|unique\w*|differen(t|tiat\w+)|first to|only (app|platform|solution|tool|product|one)|better than|faster than|cheaper than|instead of|what makes|competitive advantage|proprietary|patent\w*)\b"

REGION_WORDS = {
    "South Asia": ["india", "pakistan", "bangladesh", "sri lanka", "nepal", "hyderabad", "mumbai", "delhi", "bengaluru", "bangalore", "chennai", "telangana", "kolkata", "pune"],
}
CITY_COUNTRY = {c: "India" for c in REGION_WORDS["South Asia"][5:]} | {"usa": "United States", "u.s.": "United States", "america": "United States",
                "uk": "United Kingdom", "london": "United Kingdom", "dubai": "United Arab Emirates", "uae": "United Arab Emirates", "indian": "India", "lagos": "Nigeria"}
