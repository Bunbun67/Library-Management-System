USE library_management;

INSERT IGNORE INTO Books (isbn, title, author, genre, total_copies, available_copies) VALUES
('9780141439518', 'Pride and Prejudice', 'Jane Austen', 'Classic', 3, 3),
('9780451524935', '1984', 'George Orwell', 'Dystopian', 4, 4),
('9780547928227', 'The Hobbit', 'J.R.R. Tolkien', 'Fantasy', 3, 3),
('9780439023528', 'The Hunger Games', 'Suzanne Collins', 'Dystopian', 3, 1),
('9781338299144', 'Harry Potter and the Sorcerers Stone', 'J.K. Rowling', 'Fantasy', 4, 0),
('9780141439600', 'A Tale of Two Cities', 'Charles Dickens', 'Classic', 2, 2),
('9780156012195', 'The Little Prince', 'Antoine de Saint-Exupéry', 'Children', 3, 2),
('9781503222687', 'Alice Adventures in Wonderland', 'Lewis Carroll', 'Fantasy', 1, 1),
('9780984782857', 'Cracking the Coding Interview', 'Gayle Laakemann McDowell', 'Technology', 2, 2);