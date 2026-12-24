from dotenv import load_dotenv
import os
import voyageai


load_dotenv()

def main():
    # api_key = os.getenv("VOYAGE_API_KEY")
    # #print(f"API Key: {api_key}")
    # vo = voyageai.Client(api_key=api_key)

    vo = voyageai.Client()
    # model = "voyage-4-large"
    # result = vo.embed(["hello world"], model=model)
    # print(result.embeddings[0])
    # print(f"embedding model: {model}")
    # print(f"embedding model Dimensions: {len(result.embeddings[0])}")

    model = "voyage-3.5-lite"
    result = vo.embed(["hello world"], model=model, input_type="document", output_dimension=512)
    embeddings = result.embeddings
    #print(result.embeddings[0])
    print(f"embedding model: {model}")
    print(f"embedding model Dimensions: {len(embeddings[0])}")
    #print(f"embedding vector: {embeddings[0]}")

if __name__ == "__main__":
    # from src.mongodb_rag import main
    # main()
    main()