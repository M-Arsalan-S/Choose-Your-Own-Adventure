# from sqlalchemy.orm import Session

# from langchain_openai import ChatOpenAI
# from langchain_core.prompts import ChatPromptTemplate
# from langchain_core.output_parsers import PydanticOutputParser

# from core.prompts import STORY_PROMPT
# from models.story import Story, StoryNode
# from core.models import StoryLLMResponse, StoryNodeLLM
# from dotenv import load_dotenv
# import os

# load_dotenv()

# class StoryGenerator:

#     @classmethod
#     def _get_llm(cls):
#         openai_api_key = os.getenv("CHOREO_OPENAI_CONNECTION_OPENAI_API_KEY")
#         serviceurl = os.getenv("CHOREO_OPENAI_CONNECTION_SERVICEURL")

#         if openai_api_key and serviceurl:
#             return ChatOpenAI(model="gpt-4o-mini", api_key=openai_api_key, base_url=serviceurl)

#         return ChatOpenAI(model="gpt-4o-mini")

#     @classmethod
#     def generate_story(cls, db: Session, session_id: str, theme: str = "fantasy")-> Story:
#         llm = cls._get_llm()
#         story_parser = PydanticOutputParser(pydantic_object=StoryLLMResponse)

#         prompt = ChatPromptTemplate.from_messages([
#             (
#                 "system",
#                 STORY_PROMPT
#             ),
#             (
#                 "human",
#                 f"Create the story with this theme: {theme}"
#             )
#         ]).partial(format_instructions=story_parser.get_format_instructions())

#         raw_response = llm.invoke(prompt.invoke({}))

#         response_text = raw_response
#         if hasattr(raw_response, "content"):
#             response_text = raw_response.content

#         story_structure = story_parser.parse(response_text)

#         story_db = Story(title=story_structure.title, session_id=session_id)
#         db.add(story_db)
#         db.flush()

#         root_node_data = story_structure.rootNode
#         if isinstance(root_node_data, dict):
#             root_node_data = StoryNodeLLM.model_validate(root_node_data)

#         cls._process_story_node(db, story_db.id, root_node_data, is_root=True)

#         db.commit()
#         return story_db

#     @classmethod
#     def _process_story_node(cls, db: Session, story_id: int, node_data: StoryNodeLLM, is_root: bool = False) -> StoryNode:
#         node = StoryNode(
#             story_id=story_id,
#             content=node_data.content if hasattr(node_data, "content") else node_data["content"],
#             is_root=is_root,
#             is_ending=node_data.isEnding if hasattr(node_data, "isEnding") else node_data["isEnding"],
#             is_winning_ending=node_data.isWinningEnding if hasattr(node_data, "isWinningEnding") else node_data["isWinningEnding"],
#             options=[]
#         )
#         db.add(node)
#         db.flush()

#         if not node.is_ending and (hasattr(node_data, "options") and node_data.options):
#             options_list = []
#             for option_data in node_data.options:
#                 next_node = option_data.nextNode

#                 if isinstance(next_node, dict):
#                     next_node = StoryNodeLLM.model_validate(next_node)

#                 child_node = cls._process_story_node(db, story_id, next_node, False)

#                 options_list.append({
#                     "text": option_data.text,
#                     "node_id": child_node.id
#                 })

#             node.options = options_list

#         db.flush()
#         return node




import os
from dotenv import load_dotenv

load_dotenv()

from sqlalchemy.orm import Session
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI # New import
from core.prompts import STORY_PROMPT
from models.story import Story, StoryNode
from core.models import StoryLLMResponse, StoryNodeLLM

# Import the settings if you use them for API key loading, or directly use os.getenv

class StoryGenerator:
    @classmethod
    def _get_llm(cls):
        # Load Gemini API key from environment variables
        # Ensure you set GOOGLE_API_KEY in your .env or Coro environment variables
        google_api_key = os.getenv("GOOGLE_API_KEY")

        if google_api_key:
            # Use Gemini Pro model for story generation
            return ChatGoogleGenerativeAI(
                model="gemini-flash-latest",
                google_api_key=google_api_key
            )
        else:
            raise ValueError("GOOGLE_API_KEY environment variable not set.")

    @classmethod
    def generate_story(
        cls, db: Session, session_id: str, theme: str = "fantasy"
    ) -> Story:
        llm = cls._get_llm()
        story_parser = PydanticOutputParser(pydantic_object=StoryLLMResponse)

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", STORY_PROMPT),
                ("human", "Create the story with this theme: {theme}"),
            ]
        ).partial(format_instructions=story_parser.get_format_instructions())

        # Invoke the LLM
        raw_response = llm.invoke(prompt.format(theme=theme))

        # # Extract content from the response object
        # response_text = raw_response.content

        raw_response = llm.invoke(prompt.format(theme=theme))
        response_text = raw_response.content

        # Parse the response into your Pydantic model
        story_structure = story_parser.parse(response_text)


        # Rest of your story saving logic remains the same
        story_db = Story(
            title=story_structure.title, session_id=session_id
        )
        db.add(story_db)
        db.flush() # To get the story_db.id

        root_node_data = story_structure.rootNode
        if isinstance(root_node_data, dict):
            root_node_data = StoryNodeLLM.model_validate(root_node_data)

        cls._process_story_node(
            db, story_db.id, root_node_data, is_root=True
        )
        db.commit()

        return story_db

    # The _process_story_node method and other helper functions remain the same
    # as they handle the structure of the story nodes, not the LLM interaction.

    @classmethod
    def _process_story_node(
        cls,
        db: Session,
        story_id: int,
        node_data: StoryNodeLLM,
        is_root: bool = False,
    ) -> StoryNode:
        node = StoryNode(
            story_id=story_id,
            content=node_data.content,
            is_root=is_root,
            is_ending=node_data.isEnding,
            is_winning_ending=node_data.isWinningEnding,
        )
        db.add(node)
        db.flush()

        options_list = []
        if not node.is_ending and node_data.options and len(node_data.options) > 0:
            for option_data in node_data.options:
                next_node_data = option_data.nextNode
                if isinstance(next_node_data, dict):
                    next_node_data = StoryNodeLLM.model_validate(next_node_data)

                child_node = cls._process_story_node(
                    db, story_id, next_node_data, is_root=False
                )
                options_list.append(
                    {"text": option_data.text, "node_id": child_node.id}
                )
        node.options = options_list
        db.flush()
        return node