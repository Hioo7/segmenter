# Build & run stage
FROM node:20-alpine

# Set working directory
WORKDIR /app

# Copy package files and install dependencies
COPY package*.json ./
RUN npm install

# Copy all source code
COPY . .

# Build the app
RUN npm run build

# Expose the port you want
EXPOSE 5184

# Run the app directly using Vite preview
CMD ["npx", "vite", "preview", "--port", "5184", "--host"]