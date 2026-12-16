-- AI-assisted: SQL drafted with OpenCode guidance.
-- Student verification pending.

-- Q1: All books in the Tamil category
SELECT id, title, author
FROM books
WHERE category = 'Tamil'
ORDER BY title ASC;


-- Q2: Number of books in each category
SELECT category, COUNT(*) AS book_count
FROM books
GROUP BY category
ORDER BY category ASC;


-- Q3: Loans not yet returned
SELECT loans.id AS loan_id,
       books.title AS book_title,
       members.name AS member_name,
       loans.due_on
FROM loans
JOIN books ON loans.book_id = books.id
JOIN members ON loans.member_id = members.id
WHERE loans.returned_on IS NULL
ORDER BY loans.due_on ASC;


-- Q4: Overdue active loans
SELECT loans.id AS loan_id,
       books.title AS book_title,
       members.name AS member_name,
       loans.due_on
FROM loans
JOIN books ON loans.book_id = books.id
JOIN members ON loans.member_id = members.id
WHERE loans.returned_on IS NULL
AND loans.due_on < '2026-12-06'
ORDER BY loans.due_on ASC;


-- Q5: Available copies for every book
SELECT books.id,
       books.title,
       books.copies,
       (books.copies - COUNT(loans.id)) AS available
FROM books
LEFT JOIN loans
ON loans.book_id = books.id
AND loans.returned_on IS NULL
GROUP BY books.id, books.title, books.copies
ORDER BY books.id ASC;


-- Q6: Total fine paid by each member
SELECT members.name,
       COALESCE(SUM(loans.fine), 0) AS total_fine
FROM members
JOIN loans ON loans.member_id = members.id
GROUP BY members.id, members.name
HAVING COALESCE(SUM(loans.fine), 0) > 0
ORDER BY total_fine DESC;