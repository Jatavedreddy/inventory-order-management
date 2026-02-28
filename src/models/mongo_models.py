from pymongo import MongoClient
from datetime import datetime


class ActivityLogger:
    def __init__(self, app=None):
        self.client = None
        self.db = None
        if app:
            self.init_app(app)

    def init_app(self, app):
        self.client = MongoClient(app.config['MONGO_URI'])
        self.db = self.client[app.config.get('MONGO_DB', 'activity_logs')]

    def log_activity(self, user_id, action, details=None):
        entry = {"user_id": user_id, "action": action,
                 "details": details or {}, "timestamp": datetime.utcnow()}
        return self.db.logs.insert_one(entry)

    def get_logs(self, user_id=None, action=None,
                 start_date=None, end_date=None, limit=100):
        query = {}
        if user_id:
            query['user_id'] = user_id
        if action:
            query['action'] = action
        if start_date or end_date:
            query['timestamp'] = {}
            if start_date:
                query['timestamp']['$gte'] = start_date
            if end_date:
                query['timestamp']['$lte'] = end_date

        logs = self.db.logs.find(query).sort('timestamp', -1).limit(limit)
        result = []
        for log in logs:
            result.append({
                "_id": str(log['_id']),
                "user_id": log.get('user_id'),
                "action": log.get('action'),
                "details": log.get('details'),
                "timestamp": log['timestamp'].isoformat()
                if log.get('timestamp') else None
            })
        return result


mongo_logger = ActivityLogger()
