CREATE TABLE RestaurantChains (
    ChainID SERIAL PRIMARY KEY,
    ChainName VARCHAR(100) NOT NULL,
    HeadquartersCity VARCHAR(100)
);

CREATE TABLE Locations (
    LocationID SERIAL PRIMARY KEY,
    ChainID INT,
    Address VARCHAR(255) NOT NULL,
    City VARCHAR(100) NOT NULL,
    State VARCHAR(50),
    ZipCode VARCHAR(20),
    FOREIGN KEY (ChainID) REFERENCES RestaurantChains(ChainID)
);

CREATE TABLE MenuItems (
    ItemID SERIAL PRIMARY KEY,
    ChainID INT NOT NULL,
    ItemName VARCHAR(100) NOT NULL,
    Description TEXT,
    Price DECIMAL(10, 2) NOT NULL,
    Calories INT,
    FOREIGN KEY (ChainID) REFERENCES RestaurantChains(ChainID)
);

CREATE TABLE Orders (
    OrderID SERIAL PRIMARY KEY,
    LocationID INT NOT NULL,
    OrderTime TIMESTAMP NOT NULL,
    TotalAmount DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (LocationID) REFERENCES Locations(LocationID)
);

CREATE TABLE OrderItems (
    OrderItemID SERIAL PRIMARY KEY,
    OrderID INT NOT NULL,
    ItemID INT NOT NULL,
    Quantity INT NOT NULL,
    FOREIGN KEY (OrderID) REFERENCES Orders(OrderID),
    FOREIGN KEY (ItemID) REFERENCES MenuItems(ItemID)
);
