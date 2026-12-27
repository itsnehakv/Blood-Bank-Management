--Basic SELECT and JOIN
--1. Display all donors with their blood groups

SELECT d.*, bg.blood_group_name || bg.rh_factor AS blood_group
FROM donor d
JOIN blood_group bg ON d.blood_group_id = bg.blood_group_id;

--2. Display donation details with donor names
SELECT dn.donation_id, d.donor_name,
       dn.quantity_ml, dn.donation_date
FROM donation dn
JOIN donor d ON dn.donor_id = d.donor_id;

--3. Display all blood requests with hospital and recipient details
SELECT br.request_id, h.hospital_name,
       r.recipient_name, br.requested_quantity_ml,
       br.request_status
FROM blood_request br
JOIN hospital h ON br.hospital_id = h.hospital_id
JOIN recipient r ON br.recipient_id = r.recipient_id;

--Aggregate functions and GROUP BY
--4. Total blood donated by each donor
SELECT d.donor_name, SUM(dn.quantity_ml) AS total_donated
FROM donor d
JOIN donation dn ON d.donor_id = dn.donor_id
GROUP BY d.donor_id, d.donor_name;

--5. Available blood quantity by blood group
SELECT bg.blood_group_name || bg.rh_factor AS blood_group,
       SUM(bs.available_quantity_ml) AS total_stock
FROM blood_stock bs
JOIN blood_group bg ON bs.blood_group_id = bg.blood_group_id
GROUP BY bg.blood_group_id, bg.blood_group_name, bg.rh_factor;

--6. Blood groups with more than 500 ml available
-- NOT IMPLEMENTED
SELECT bg.blood_group_name || bg.rh_factor AS blood_group,
       SUM(bs.available_quantity_ml) AS total_stock
FROM blood_stock bs
JOIN blood_group bg ON bs.blood_group_id = bg.blood_group_id
GROUP BY bg.blood_group_id, bg.blood_group_name, bg.rh_factor
HAVING SUM(bs.available_quantity_ml) > 500;

--Subqueries
--7. Donors who have never donated blood
SELECT *
FROM donor d
WHERE NOT EXISTS (
    SELECT 1
    FROM donation dn
    WHERE dn.donor_id = d.donor_id
);

--8. Donations with quantity greater than the average donation
SELECT *
FROM donation
WHERE quantity_ml > (
    SELECT AVG(quantity_ml)
    FROM donation
);

--9. Hospitals that have submitted at least one request
-- NOT IMPLEMENTED
SELECT *
FROM hospital
WHERE hospital_id IN (
    SELECT hospital_id
    FROM blood_request
);

--LEFT JOIN and reporting
--10. All hospitals and their request counts, including hospitals with zero requests
SELECT h.hospital_name,
       COUNT(br.request_id) AS total_requests
FROM hospital h
LEFT JOIN blood_request br ON h.hospital_id = br.hospital_id
GROUP BY h.hospital_id, h.hospital_name;

--11. All requests and their issued quantities
-- NOT IMPLEMENTED
SELECT br.request_id,
       br.requested_quantity_ml,
       COALESCE(SUM(bi.issued_quantity_ml), 0) AS issued_quantity
FROM blood_request br
LEFT JOIN blood_issue bi ON br.request_id = bi.request_id
GROUP BY br.request_id;

--Filtering and sorting
--12. Display pending requests
-- NOT IMPLEMENTED
SELECT *
FROM blood_request
WHERE request_status = 'Pending'
ORDER BY request_date DESC;

--13. Display stock batches expiring within the next 30 days
SELECT *
FROM blood_stock
WHERE expiry_date BETWEEN CURRENT_DATE
                      AND CURRENT_DATE + INTERVAL '30 days'
ORDER BY expiry_date;

--14. Find the donor who made the highest total donation
SELECT d.donor_name, SUM(dn.quantity_ml) AS total_donated
FROM donor d
JOIN donation dn ON d.donor_id = dn.donor_id
GROUP BY d.donor_id, d.donor_name
ORDER BY total_donated DESC
LIMIT 1;

--15. Display requests that are fully fulfilled
SELECT br.request_id,
       r.recipient_name,
       br.requested_quantity_ml,
       SUM(bi.issued_quantity_ml) AS total_issued
FROM blood_request br
JOIN recipient r ON br.recipient_id = r.recipient_id
JOIN blood_issue bi ON br.request_id = bi.request_id
GROUP BY br.request_id, r.recipient_name,
         br.requested_quantity_ml
HAVING SUM(bi.issued_quantity_ml) >= br.requested_quantity_ml;