ExpiryGuard - Read Me First

Thank you for choosing ExpiryGuard.

ExpiryGuard is a desktop application designed to help small retail shops, petrol stations, corner shops and mini markets track product expiry dates, reduce wasted stock, manage discounts, and monitor stock batches.

--------------------------------------------------
1. HOW TO OPEN THE APP
--------------------------------------------------

Double click:

ExpiryGuard.exe

The app may take a few seconds to open the first time.

--------------------------------------------------
2. DEFAULT LOGIN DETAILS
--------------------------------------------------

Admin login:

Username: admin
Password: admin123

Staff login:

Username: staff
Password: staff123

Important:
After installation, the admin should create or update staff user accounts from the Users section.

--------------------------------------------------
3. IMPORTANT FILES
--------------------------------------------------

Do not delete these files or folders:

ExpiryGuard.exe
expiryguard.db
backups

expiryguard.db stores your product data, users, stock batches, audit logs, settings and removed product history.

The backups folder stores database backups created from inside the app.

--------------------------------------------------
4. ADMIN FEATURES
--------------------------------------------------

Admin users can:

Add product batches
Update product batches
Remove product batches
Import CSV product data
Export full stock CSV
Export expiry reports
View today checklist
View removed stock history
View audit logs
Backup the database
Change settings
Manage users
Logout and switch users

--------------------------------------------------
5. STAFF FEATURES
--------------------------------------------------

Staff users can:

View dashboard
Search products
Filter products
View today checklist
Remove expired or unwanted stock
Select remove reason
Export expiry report
View removed stock history
View audit logs
Logout and switch users

Staff users cannot add or update product batches, import CSV files, change settings, manage users, or create full backups.

--------------------------------------------------
6. HOW TO ADD A PRODUCT BATCH
--------------------------------------------------

Login as admin.

Click Add New Batch or use the Product Batch form.

Enter:

Barcode
Product name
Category
Supplier
Batch code
Quantity
Expiry date
Price per item
Discount, if required

Click Save.

--------------------------------------------------
7. HOW BARCODE WORKS
--------------------------------------------------

The barcode field can be used in two ways:

Type the barcode manually
Scan the barcode using a USB barcode scanner

A normal USB barcode scanner works like a keyboard. Click inside the Barcode field, scan the item, and the barcode number will appear automatically.

Current version:
The barcode is stored for searching and identifying products. It does not automatically fill product details from the internet.

--------------------------------------------------
8. HOW TO REMOVE STOCK
--------------------------------------------------

Select a product batch from the table.

Click Remove.

Choose a remove reason:

Expired
Damaged
Sold
Returned
Wasted
Incorrect Entry
Other

Confirm removal.

The removed product is saved in Removed History.

--------------------------------------------------
9. HOW TO IMPORT CSV
--------------------------------------------------

Login as admin.

Click Import CSV.

Choose a CSV file with these columns:

barcode
name
category
supplier
batch_code
quantity
expiry_date
price
discount_percent

Example expiry date format:

2026-05-30

--------------------------------------------------
10. HOW TO EXPORT REPORTS
--------------------------------------------------

Use Export CSV to export all stock data.

Use Expiry Report to export products that are expired, expiring soon, or discounted.

--------------------------------------------------
11. HOW TO BACKUP DATA
--------------------------------------------------

Login as admin.

Click Backup Data.

A backup copy of the database will be created in the backups folder.

You should create a backup regularly.

--------------------------------------------------
12. UPDATING THE APP
--------------------------------------------------

If you receive a new version of ExpiryGuard, replace only:

ExpiryGuard.exe

Do not delete:

expiryguard.db
backups

Your data is stored in expiryguard.db.

--------------------------------------------------
13. TROUBLESHOOTING
--------------------------------------------------

If the app opens with no data:
Make sure expiryguard.db is in the same folder as ExpiryGuard.exe.

If the app does not open:
Restart the computer and try again.

If data is missing:
Check the backups folder.

If the app shows a Windows security warning:
Click More info, then Run anyway, only if the file came from the official ExpiryGuard provider.

--------------------------------------------------
14. SUPPORT
--------------------------------------------------

For support, contact:

Email: sxhiruuk@gmail.com
Phone: 07404127434

Please include:

Your shop name
App version
Screenshot of the issue
What you were trying to do
