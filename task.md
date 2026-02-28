Cloud-Native Inventory & Order Management System and Use frontend (bootstrap) for end point
Build a containerized backend system that manages:
* Users
* Products
* Orders
* Inventory
* Activity Logs
Using:
* SQL (MySQL)
* MongoDB
* ORM
* REST APIs
* Docker
* GitHub Actions CI/CD
* Integration Testing


Create a GitHub repository for the project.
Initialize project with backend framework (flask).
Create folder structure:
src/
db/
docker/
tests/
Add environment configuration file.
Configure linting tools.
Create base README.md.
Add initial .gitignore.
Define project architecture diagram.
Create basic REST server.
Add health-check endpoint.

SQL Database Design 
Create tables:
Users
Products
Orders
Order_Items
Inventory
Define primary keys.
Define foreign keys.
Add constraints (NOT NULL, UNIQUE).
Add timestamps.
Write SQL schema migration.
Insert seed data.
Verify relational integrity.

CRUD Operations 
Create User (API).
Read User by ID.
Update User.
Delete User.
Create Product.
Read Product List.
Update Product Price.
Delete Product.
Create Order.
Read Order Details with JOIN.

ORM Integration 
Install ORM (SQLAlchemy).
Map Users table to ORM model.
Map Products model.
Map Orders model.
Implement ORM-based CRUD.
Add ORM relationships.
Implement pagination using ORM.
Compare raw SQL vs ORM queries.

MongoDB
Create Logs collection.
Create Activity schema.
Store user login logs.
Store order status history.
Implement MongoDB insert API.
Implement MongoDB fetch API.
Implement filtering logs by date.

JSON Parsing 
Accept JSON order request.
Parse nested product data.
Validate JSON structure.
Convert JSON → SQL records.
Convert SQL data → JSON response.
Store JSON logs in MongoDB.

Dockerization 
Write Dockerfile for backend.
Containerize SQL database.
Containerize MongoDB.
Create docker-compose.yml.
Configure service networking.
Add volume persistence.
Run multi-container setup.
Test container communication.

GitHub Actions CI
Create GitHub Actions workflow.
Add build step.
Add lint check.
Add automated tests.
Add Docker image build.
Push Docker image to registry.

Database Testing 
Write unit tests for SQL CRUD.
Write tests for MongoDB logging.
Create integration test:
Order → SQL + Log → MongoDB
Automate tests via GitHub Actions.

instructions : 
1. ensure you the frotend looks good 
2. dont overengineer 
3. have a proper structure as mentioned 
4. dont write big complex code , keep it simple and readable , yet efficient. 
5. in frontend mention "In this project we can acccess mysql and also nosql databases"
6. if asked sql the data should be coming from rows and columns and if asked nosql the data should be coming from documents .
