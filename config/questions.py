'''
Author:     Sai Vignesh Golla
LinkedIn:   https://www.linkedin.com/in/saivigneshgolla/

Copyright (C) 2024 Sai Vignesh Golla

License:    GNU Affero General Public License
            https://www.gnu.org/licenses/agpl-3.0.en.html
            
GitHub:     https://github.com/GodsScion/Auto_job_applier_linkedIn

Support me: https://github.com/sponsors/GodsScion

version:    26.01.20.5.08
'''


###################################################### APPLICATION INPUTS ######################################################


# >>>>>>>>>>> Easy Apply Questions & Inputs <<<<<<<<<<<

# Give an relative path of your default resume to be uploaded. If file in not found, will continue using your previously uploaded resume in LinkedIn.
default_resume_path = "/Users/Lucifer/Downloads/Luv_Resume_AWS_SA (2).pdf"

# What do you want to answer for questions that ask about years of experience you have, this is different from current_experience? 
years_of_experience = "1"          # A number in quotes Eg: "0","1","2","3","4", etc.

# Do you need visa sponsorship now or in future?
require_visa = "No"               # "Yes" or "No"

# What is the link to your portfolio website, leave it empty as "", if you want to leave this question unanswered
website = "https://parzival5880.github.io/luvpatel.github.io/"                        # "www.example.bio" or "" and so on....

# Please provide the link to your LinkedIn profile.
linkedIn = "https://www.linkedin.com/in/luvpatel2001/"       # "https://www.linkedin.com/in/example" or "" and so on...

# What is the status of your citizenship? # If left empty as "", tool will not answer the question. However, note that some companies make it compulsory to be answered
# Valid options are: "U.S. Citizen/Permanent Resident", "Non-citizen allowed to work for any employer", "Non-citizen allowed to work for current employer", "Non-citizen seeking work authorization", "Canadian Citizen/Permanent Resident" or "Other"
us_citizenship = "Non-citizen allowed to work for any employer"



## SOME ANNOYING QUESTIONS BY COMPANIES 🫠 ##

# What to enter in your desired salary question (American and European), What is your expected CTC (South Asian and others)?, only enter in numbers as some companies only allow numbers,
desired_salary = 80000          # 80000, 90000, 100000 or 120000 and so on... Do NOT use quotes
'''
Note: If question has the word "lakhs" in it (Example: What is your expected CTC in lakhs), 
then it will add '.' before last 5 digits and answer. Examples: 
* 2400000 will be answered as "24.00"
* 850000 will be answered as "8.50"
And if asked in months, then it will divide by 12 and answer. Examples:
* 2400000 will be answered as "200000"
* 850000 will be answered as "70833"
'''

# What is your current CTC? Some companies make it compulsory to be answered in numbers...
current_ctc = 0            # 800000, 900000, 1000000 or 1200000 and so on... Do NOT use quotes
'''
Note: If question has the word "lakhs" in it (Example: What is your current CTC in lakhs), 
then it will add '.' before last 5 digits and answer. Examples: 
* 2400000 will be answered as "24.00"
* 850000 will be answered as "8.50"
# And if asked in months, then it will divide by 12 and answer. Examples:
# * 2400000 will be answered as "200000"
# * 850000 will be answered as "70833"
'''

# (In Development) # Currency of salaries you mentioned. Companies that allow string inputs will add this tag to the end of numbers. Eg: 
# currency = "INR"                 # "USD", "INR", "EUR", etc.

# What is your notice period in days?
notice_period = 0                   # Any number >= 0 without quotes. Eg: 0, 7, 15, 30, 45, etc.
'''
Note: If question has 'month' or 'week' in it (Example: What is your notice period in months), 
then it will divide by 30 or 7 and answer respectively. Examples:
* For notice_period = 66:
  - "66" OR "2" if asked in months OR "9" if asked in weeks
* For notice_period = 15:"
  - "15" OR "0" if asked in months OR "2" if asked in weeks
* For notice_period = 0:
  - "0" OR "0" if asked in months OR "0" if asked in weeks
'''

# Your LinkedIn headline in quotes Eg: "Software Engineer @ Google, Masters in Computer Science", "Recent Grad Student @ MIT, Computer Science"
linkedin_headline = "Full Stack Software Engineer at Kingship AI | MS CS at SMU | Data Engineer | Solutions Architect | AI Engineer |  Machine Learning, Python, AWS, Terraform, Prompt Engineering | Research Intern" # "Headline" or "" to leave this question unanswered

# Your summary in quotes, use \n to add line breaks if using single quotes "Summary".You can skip \n if using triple quotes """Summary"""
linkedin_summary = """
I build production-grade agentic AI systems — the kind that have to work reliably when real users depend on them.

Currently a founding engineer at SPREE (Kingship AI), where I own the AI backend end-to-end: multi-agent reasoning pipelines, RAG architectures, LLM orchestration across OpenAI, Anthropic, and Gemini, and the observability layer that keeps it all debuggable in production. I joined as one of four engineers and built the agentic core from scratch.

Before that, I spent 16 months as a Teaching Assistant at SMU supporting 200+ students across AI/ML and distributed systems — which taught me how to explain complex systems clearly to any audience, technical or not.

And before that, ISRO — where I designed a mission-critical satellite data pipeline processing 22 GB/day at 99.5% availability, under real operational pressure.
"""

'''
Note: If left empty as "", the tool will not answer the question. However, note that some companies make it compulsory to be answered. Use \n to add line breaks.
''' 

# Your cover letter in quotes, use \n to add line breaks if using single quotes "Cover Letter".You can skip \n if using triple quotes """Cover Letter""" (This question makes sense though)
cover_letter = """
Luv Patel
Dallas, TX  •  Software Engineer  •  MS Computer Science, SMU

March 2026
Hi there,
I'm a software engineer with a recent MS in Computer Science (AI/ML) from SMU, currently building backend systems at an early-stage AI startup in Dallas. I'm writing because I'm looking for a role where I can do the kind of work I actually care about — shipping AI-powered products that solve real problems, not just running experiments in a notebook.
At my current company, I own the backend end-to-end. That means I've built the full stack of our AI pipeline — from LLM orchestration across OpenAI, Anthropic, and Gemini, to RAG-based retrieval systems, to the FastAPI services and MongoDB infrastructure underneath it all. When our feed latency was too high because we were generating LLM content synchronously, I redesigned the architecture to decouple generation from serving and pre-warm user buffers during onboarding. It's the kind of problem I love: part systems design, part product thinking, part "just make it fast."
I'm early in my career, and I know that. But I've consistently been the person who takes ownership of ambiguous problems — whether that's architecting an agentic pipeline with LangGraph, standing up cloud infrastructure on AWS, or helping non-technical teammates understand what's actually happening under the hood. My time as a TA at SMU gave me a real appreciation for translating technical complexity into something people can act on, which I think matters just as much as writing clean code.
On the technical side: Python is my home language, but I'm comfortable across the stack — TypeScript, Next.js, MongoDB, and I hold AWS Solutions Architect and Terraform certifications. I've built with LangChain, LangGraph, and multi-provider LLM integrations in production, not just tutorials. On the side, I'm building a civic-tech platform (RateMyRental) that pulls eviction records and property data to help Dallas renters make better decisions — the kind of project where the engineering has to serve a real user need or it doesn't matter.
I'm looking for a team that moves fast, values ownership, and builds things that actually ship. If that sounds like your team, I'd love to chat — even just 15 minutes to learn more about what you're working on.
Thanks for your time,
Luv Patel

"""
##> ------ Dheeraj Deshwal : dheeraj9811 Email:dheeraj20194@iiitd.ac.in/dheerajdeshwal9811@gmail.com - Feature ------

# Your user_information_all letter in quotes, use \n to add line breaks if using single quotes "user_information_all".You can skip \n if using triple quotes """user_information_all""" (This question makes sense though)
# We use this to pass to AI to generate answer from information , Assuing Information contians eg: resume  all the information like name, experience, skills, Country, any illness etc. 
user_information_all = """
LUV PATEL
469-690-9612 | luvpatel2001@gmail.com | Dallas, TX | LinkedIn | GitHub | Portfolio
SUMMARY
Applied AI Engineer with hands-on experience building and deploying conversational AI agents, RAG pipelines, and production-grade agentic workflows. Proficient in Python, cloud infrastructure (AWS, GCP), Terraform, and Kubernetes-based deployments. Experienced in architecting integrations between AI systems and enterprise infrastructure, optimizing RAG chunking to reduce hallucinations, and building evaluation pipelines for multi-agent systems. Strong cross-functional collaborator with a track record of transitioning prototypes to scalable, secure AI solutions.
TECHNICAL SKILLS
Languages: Python (Advanced), SQL, JavaScript/TypeScript, Bash, C/C++
Conversational AI & Agents: LLM API integration (OpenAI, Claude, Vertex AI), RAG pipelines, prompt engineering, structured outputs, vector stores (Pinecone, ChromaDB), embeddings, multi-agent patterns (ReAct, self-reflection), evaluation frameworks
Cloud & Infrastructure: AWS (EC2, S3, Lambda, EKS, API Gateway, VPC, IAM), GCP (Compute Engine, Cloud Functions, GKE, Cloud Storage, IAM), Terraform (IaC), Docker, Kubernetes, CI/CD (GitHub Actions)
Full-Stack & Backend: FastAPI, REST APIs, microservices, async programming, Redis caching, React Native integration
MLOps & Observability: MLflow, Airflow, experiment tracking, logging/metrics, distributed tracing, monitoring, debugging distributed systems
Collaboration: Cross-functional teamwork, technical documentation, customer-facing communication, Agile/Scrum
EDUCATION
Master of Science, Computer Science – AI & ML Specialization | GPA: 3.83
Southern Methodist University | August 2023 – May 2025
Bachelor of Technology, Computer Science | GPA: 3.36
Dharmsinh Desai University | July 2019 – May 2023
PROFESSIONAL EXPERIENCE
AI Engineer | SPREE (Kingship AI) | Remote
September 2025 – Present
•	Inherited a conversational AI prototype with inconsistent responses and high latency, requiring transition to a production-grade agentic workflow for an AI-powered commerce platform.
•	Owned end-to-end engineering of conversational agent deployment, including RAG pipeline optimization, multi-agent tool selection logic, and integration with enterprise APIs and backend microservices.
•	Architected RAG pipelines with optimized chunking strategies and vector embeddings (Pinecone) to reduce hallucinations; implemented ReAct-style reasoning patterns and evaluation frameworks to measure agent performance across releases.
•	Reduced API latency by 25% and increased user engagement by 15%; built observability framework with conversation ID tracing and event logging to debug agent logic and resolve failures in real-time.
Research Assistant – Applied AI | Southern Methodist University | Dallas, TX
January 2025 – June 2025
•	Worked on AI research projects requiring scalable cloud infrastructure and reproducible ML pipelines for large-scale NLP experimentation.
•	Responsible for architecting distributed training systems on AWS/GCP and building evaluation pipelines to optimize model performance.
•	Built scalable AI systems on cloud infrastructure using Ray for distributed workloads; deployed containerized workloads on Kubernetes (EKS/GKE) and automated infrastructure provisioning with Terraform.
•	Improved model accuracy by 12% through systematic evaluation; reduced experiment-to-deployment time by 30% by establishing reproducible environments and CI/CD workflows with MLflow tracking.
Systems Engineer Intern | Indian Space Research Organization (ISRO) | India
December 2022 – April 2023
•	Architected integration between legacy satellite data systems and new processing pipelines on Linux/HPC infrastructure for mission-critical storm surge prediction.
•	Designed end-to-end data architecture processing ~22GB/day, defining interfaces between data ingestion, numerical modeling, and output generation across distributed systems with security constraints.
•	Built fault-tolerant orchestration layer with retry logic, monitoring, and alerting; ensured seamless data flow between legacy file systems and modern processing infrastructure.
•	Achieved 99.5% system availability and accelerated operational reporting by 40%; implemented logging and tracing to troubleshoot live system issues during critical operational windows.
RELEVANT PROJECTS
Multi-Agent Conversational System | Python, LangChain, Kubernetes, GCP
•	Built a multi-agent conversational AI system using ReAct patterns and hierarchical delegation to handle complex, multi-step user queries across 500+ technical documents.
•	Implemented self-reflection mechanisms for agents to validate tool selection and reasoning chains before generating final responses.
•	Deployed on GKE with Kubernetes orchestration for auto-scaling; used Terraform to provision GCP infrastructure including Cloud Storage, IAM roles, and networking.
•	Achieved sub-2s response times handling 1000+ daily queries with conversation ID tracing for debugging agent logic across distributed services.
AI-Powered Medical Literature Q&A System | RAG, FastAPI, AWS
•	Built a production-grade RAG system answering clinical questions by retrieving evidence from PubMed abstracts and generating grounded summaries with citations.
•	Architected ingestion pipeline (cleaning → chunking → embedding) with optimized chunk sizes to balance context relevance and reduce hallucinations.
•	Designed prompts with citation-first answering, uncertainty handling, and structured JSON outputs for seamless integration with downstream healthcare systems.
•	Deployed FastAPI service on AWS with request logging, rate limiting, and fallback behavior for low-confidence retrieval cases.
Serverless AI Processing Pipeline | AWS Lambda, Terraform, Kubernetes
•	Built an event-driven pipeline using S3-triggered Lambda functions to process uploads automatically and scale without manual provisioning.
•	Automated infrastructure deployment using Terraform for IAM roles, Lambda configurations, EKS cluster setup, and VPC networking.
•	Integrated CloudWatch monitoring and SNS notifications to surface processing status and failures in real-time for faster debugging.
•	Tuned Lambda memory/runtime to reduce compute costs by 40%; implemented Kubernetes-based batch processing for large workloads with graceful failure handling.
Distributed ML Training Infrastructure | Ray, GCP, Kubernetes, Terraform
•	Research team needed faster iteration for large-scale model training across multiple hyperparameter configurations on cloud infrastructure.
•	Architected scalable AI training system on GCP using Ray for parallel workloads; deployed on GKE with Kubernetes for container orchestration and auto-scaling.
•	Automated GCP resource provisioning with Terraform (Compute Engine, Cloud Storage, IAM, VPC); integrated MLflow for experiment tracking and model versioning.
•	Reduced training time by 60% and enabled reproducible experiments across environments with full artifact lineage and evaluation pipelines.
CERTIFICATIONS
AWS Solutions Architect – Associate | HashiCorp Terraform – Associate | Supervised Machine Learning (Stanford/DeepLearning.AI) | Databricks Data Engineer – Associate | Google Cloud Fundamentals (Coursera)

"""
##<
'''
Note: If left empty as "", the tool will not answer the question. However, note that some companies make it compulsory to be answered. Use \n to add line breaks.
''' 

# Name of your most recent employer
recent_employer = "SPREE" # "", "Lala Company", "Google", "Snowflake", "Databricks"

# Example question: "On a scale of 1-10 how much experience do you have building web or mobile applications? 1 being very little or only in school, 10 being that you have built and launched applications to real users"
confidence_level = "10"             # Any number between "1" to "10" including 1 and 10, put it in quotes ""
##



# >>>>>>>>>>> RELATED SETTINGS <<<<<<<<<<<

## Allow Manual Inputs
# Should the tool pause before every submit application during easy apply to let you check the information?
pause_before_submit = True         # True or False, Note: True or False are case-sensitive
'''
Note: Will be treated as False if `run_in_background = True`
'''

# Should the tool pause if it needs help in answering questions during easy apply?
# Note: If set as False will answer randomly...
pause_at_failed_question = True    # True or False, Note: True or False are case-sensitive
'''
Note: Will be treated as False if `run_in_background = True`
'''
##

# Do you want to overwrite previous answers?
overwrite_previous_answers = False # True or False, Note: True or False are case-sensitive







############################################################################################################
'''
THANK YOU for using my tool 😊! Wishing you the best in your job hunt 🙌🏻!

Sharing is caring! If you found this tool helpful, please share it with your peers 🥺. Your support keeps this project alive.

Support my work on <PATREON_LINK>. Together, we can help more job seekers.

As an independent developer, I pour my heart and soul into creating tools like this, driven by the genuine desire to make a positive impact.

Your support, whether through donations big or small or simply spreading the word, means the world to me and helps keep this project alive and thriving.

Gratefully yours 🙏🏻,
Sai Vignesh Golla
'''
############################################################################################################