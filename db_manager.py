"""
Database Manager Module
Handles all MongoDB operations
"""

import uuid
from datetime import datetime
from pymongo import MongoClient
from config import (
    MONGO_URI, DATABASE_NAME,
    COLLECTION_JD, COLLECTION_RESUMES, COLLECTION_RESULTS, COLLECTION_RUBRICS
)


class DatabaseManager:
    def __init__(self):
        """Initialize MongoDB connection"""
        self.client = MongoClient(MONGO_URI)
        self.db = self.client[DATABASE_NAME]

        self.jd_collection = self.db[COLLECTION_JD]
        self.resumes_collection = self.db[COLLECTION_RESUMES]
        self.results_collection = self.db[COLLECTION_RESULTS]
        self.rubrics_collection = self.db[COLLECTION_RUBRICS]

    # ============== JD Operations ==============

    def save_jd(self, jd_data, filename):
        """
        Save parsed JD to database

        Args:
            jd_data: Parsed JD dictionary
            filename: Original file name

        Returns:
            str: Generated JD ID
        """
        jd_id = "JD_" + str(uuid.uuid4())[:8].upper()

        jd_document = {
            'jd_id': jd_id,
            'filename': filename,
            'timestamp': datetime.now().isoformat(),
            **jd_data
        }

        self.jd_collection.insert_one(jd_document)
        return jd_id

    def get_jd(self, jd_id):
        """Get JD by ID"""
        return self.jd_collection.find_one({'jd_id': jd_id})

    def get_all_jds(self):
        """Get all JDs"""
        return list(self.jd_collection.find({}, {'_id': 0}))

    def delete_jd(self, jd_id):
        """Delete JD and all associated data"""
        self.jd_collection.delete_one({'jd_id': jd_id})
        self.resumes_collection.delete_many({'jd_id': jd_id})
        self.results_collection.delete_many({'jd_id': jd_id})
        self.rubrics_collection.delete_one({'jd_id': jd_id})

    # ============== Rubrics Operations ==============

    def save_rubrics(self, jd_id, rubrics_data):
        """
        Save rubrics configuration for a JD

        Args:
            jd_id: JD identifier
            rubrics_data: Rubrics configuration dictionary

        Returns:
            bool: Success status
        """
        rubrics_document = {
            'jd_id': jd_id,
            'timestamp': datetime.now().isoformat(),
            **rubrics_data
        }

        # Update if exists, insert if not
        result = self.rubrics_collection.update_one(
            {'jd_id': jd_id},
            {'$set': rubrics_document},
            upsert=True
        )

        return True

    def get_rubrics(self, jd_id):
        """Get rubrics configuration for a JD"""
        return self.rubrics_collection.find_one({'jd_id': jd_id})

    # ============== Resume Operations ==============

    def save_resume(self, resume_data, jd_id, filename):
        """
        Save parsed resume to database

        Args:
            resume_data: Parsed resume dictionary
            jd_id: Associated JD ID
            filename: Original file name

        Returns:
            str: Generated Resume ID
        """
        resume_id = "RES_" + str(uuid.uuid4())[:8].upper()

        resume_document = {
            'resume_id': resume_id,
            'jd_id': jd_id,
            'filename': filename,
            'timestamp': datetime.now().isoformat(),
            **resume_data
        }

        self.resumes_collection.insert_one(resume_document)
        return resume_id

    def get_resume(self, resume_id):
        """Get resume by ID"""
        return self.resumes_collection.find_one({'resume_id': resume_id})

    def get_resumes_for_jd(self, jd_id):
        """Get all resumes for a specific JD"""
        return list(self.resumes_collection.find({'jd_id': jd_id}, {'_id': 0}))

    def count_resumes_for_jd(self, jd_id):
        """Count resumes for a JD"""
        return self.resumes_collection.count_documents({'jd_id': jd_id})

    # ============== Evaluation Results Operations ==============

    def save_evaluation_results(self, results_list):
        """
        Save evaluation results

        Args:
            results_list: List of evaluation result dictionaries

        Returns:
            int: Number of results saved
        """
        if not results_list:
            return 0

        # Add result IDs and timestamps
        for result in results_list:
            result['result_id'] = "RESULT_" + str(uuid.uuid4())[:8].upper()
            result['timestamp'] = datetime.now().isoformat()

        self.results_collection.insert_many(results_list)
        return len(results_list)

    def get_results_for_jd(self, jd_id):
        """Get all evaluation results for a JD"""
        return list(self.results_collection.find({'jd_id': jd_id}, {'_id': 0}))

    def get_top_candidates(self, jd_id, limit=10):
        """Get top N candidates for a JD"""
        results = list(self.results_collection.find(
            {'jd_id': jd_id},
            {'_id': 0}
        ).sort('rank', 1).limit(limit))

        return results

    def clear_results_for_jd(self, jd_id):
        """Clear previous evaluation results for a JD"""
        self.results_collection.delete_many({'jd_id': jd_id})

    # ============== Statistics & Analytics ==============

    def get_jd_statistics(self, jd_id):
        """Get statistics for a JD"""
        resume_count = self.count_resumes_for_jd(jd_id)
        results_count = self.results_collection.count_documents({'jd_id': jd_id})

        results = self.get_results_for_jd(jd_id)

        stats = {
            'total_resumes': resume_count,
            'evaluated_count': results_count,
            'pending_evaluation': resume_count - results_count
        }

        if results:
            scores = [r.get('overall_score', 0) for r in results]
            stats['average_score'] = round(sum(scores) / len(scores), 2)
            stats['highest_score'] = max(scores)
            stats['lowest_score'] = min(scores)

        return stats

    def close(self):
        """Close MongoDB connection"""
        self.client.close()