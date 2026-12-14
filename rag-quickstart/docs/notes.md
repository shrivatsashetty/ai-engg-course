# RAG Quickstart

## References

* [Qdrant DB Local Quickstart](https://qdrant.tech/documentation/quickstart/)
* [Langchain](https://www.langchain.com/langchain)

## Setup Vector DB

We will set up Qdrant Vector database locally in our system using docker for this:

1. In your working directory, create a `docker-compose.yml` file:
    ```yml
    services:
        vector-db: 
            image: qdrant/qdrant
            ports:
                - 6333:6333
    ```

2. Start the services within the compose file:

    ```sh
    docker compose up
    ```

## Install LangChain & Setup Document Loaders

1. Create a pythoon virtual env:
    ```sh
    # create a virtual env
    python3 -m venv .venv

    # activate the virtual env
    source .venv/bin/activate
    ```

2. Install Langchain and langchain document loader for PDF:

    ```sh
    # for loading the pdf document file as a langchain document
    pip install -U langchain-community pypdf

    # for splitting the documents to chunks
    pip install -U langchain-text-splitters

    # OpenAI embedding model
    pip install -U langchain-openai

    # Quadrant DB Connector
    pip install -U langchain-qdrant

    # Update the requirements file
    pip freeze > requirements.txt
    ```

    > [!NOTE]
    > The option `-U` used in the above commands is the short form of `--upgrade`. 
    > It tells `pip` to upgrade the named packages to the latest available version if they're already installed.