# ExpiryGuard

ExpiryGuard is a desktop application designed to help small retail businesses manage product expiry dates, stock batches, discounts, and potential waste.

The idea for this project came from a real-world retail problem: small shops, petrol stations, and corner shops often manage expiry checks manually, which can lead to missed products, unnecessary waste, and financial loss. ExpiryGuard provides a simple digital solution that helps staff monitor products more clearly and take action before items expire.

## Project Overview

ExpiryGuard is built as a Python desktop application with a local SQLite database. It provides separate admin and staff access, allowing different users to carry out tasks depending on their role.

The system allows users to add product batches, track expiry dates, view expiring and expired stock, apply discounts, remove stock with a reason, export reports, and keep an audit history of important actions.

This project demonstrates my ability to design and develop a practical software solution that includes data storage, user roles, GUI design, file handling, reporting, and application packaging.

## Key Features

### Admin Features

- Add new product batches
- Update existing product batches
- Remove product batches
- Manage product categories, suppliers, quantities, prices, discounts, and expiry dates
- View total batches, expiring products, expired products, low stock items, discounted products, stock value, and possible waste value
- Import product data from CSV files
- Export stock and expiry reports
- View removed stock history
- View audit logs
- Backup the database
- Manage users
- Change system settings
- Logout and switch users

### Staff Features

- View stock dashboard
- Search and filter products
- View today’s expiry checklist
- Remove expired or unwanted stock
- Select a reason when removing stock
- View removed product history
- View audit logs
- Export expiry reports
- Logout and switch users

## Barcode Support

ExpiryGuard includes a barcode field for product identification. A standard USB barcode scanner can be used because most scanners work like a keyboard.

Basic workflow:

```text
1. Click inside the Barcode field
2. Scan the product barcode
3. The barcode number appears automatically
4. Fill in the product details
5. Save the product batch

In the current version, the barcode is stored for searching and identifying products. A future improvement would be to automatically retrieve or auto-fill product details when an existing barcode is scanned.
Technologies Used

•	Python 
•	Tkinter 
•	SQLite 
•	tkcalendar 
•	CSV file handling 
•	PyInstaller 

Database
The application uses SQLite for local data storage. SQLite was chosen because it is lightweight, does not require a separate database server, and is suitable for desktop applications.

The database stores:
•	User accounts 
•	Product details 
•	Stock batches 
•	Expiry dates 
•	Discount values 
•	Removed stock history 
•	Audit logs 
•	System settings 

Running the Application

Clone the repository:
git clone https://github.com/sxhiru0725/ExpiryGuard.git

Go into the project folder:

cd ExpiryGuard
Install the required package:
python -m pip install tkcalendar
Run the application:
python gui_app.py


Default Login Details

Admin account:
Username: admin
Password: admin123

Staff account:
Username: staff
Password: staff123

These default details are included for testing and demonstration purposes. In a real environment, the admin password should be changed before using the system.
Building the Executable
The application can be packaged into a Windows executable using PyInstaller.

Install PyInstaller:

python -m pip install pyinstaller
Build the executable:
python -m PyInstaller --onefile --windowed --clean --name ExpiryGuard --icon expiryguard.ico gui_app.py

The generated executable will be created inside the dist folder.
Example Customer Folder Structure

For local desktop use, the final application folder can be organised like this:

ExpiryGuard
│
├── ExpiryGuard_v1.0.exe
├── expiryguard.db
├── backups
├── User_Guide.pdf
└── Read_Me_First.txt

The expiryguard.db file contains the application data, so it should not be deleted.
Future Improvements

Planned improvements include:
•	Licence key system 
•	Improved barcode auto-fill functionality 
•	More detailed reporting and analytics 
•	Graphs for waste value and stock trends 
•	Installer setup for easier customer installation 
•	Cloud backup option 
•	Multi-branch or multi-shop support 
•	Automatic update system 

What I Learned

Through this project, I gained practical experience in:
•	Designing a desktop GUI application 
•	Working with SQLite databases 
•	Creating user roles and access control 
•	Handling CSV import and export 
•	Building reports and audit logs 
•	Managing local application data 
•	Packaging a Python application into an executable 
•	Thinking about software from a real business/user perspective 

Author
Developed by Sahiru.
This project was created as part of my learning and portfolio development as a Computer Science student.